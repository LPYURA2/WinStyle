"""Host-side resource ownership and shared-service session regression tests."""
from pathlib import Path
import tempfile
import unittest

from runtime.session_lifetime import SessionLifetime
from ws09d.broker import Session, EVENT_CREATE, EVENT_SET, EVENT_WAIT
from ws06b import broker as wire
from ws06d import broker as registry_wire
from ws08a import broker as audio_wire
from ws07c import broker as window_wire
from wsfiles import FileBroker, Grant
from wsregistry import Registry
from wsaudio import AudioService
from wswindows import WindowService
from wsbroker import ProtocolError


class LifetimeTests(unittest.TestCase):
    def test_reverse_release_and_idempotence(self):
        owner = SessionLifetime()
        released = []
        for name in ('file', 'registry', 'audio'):
            self.assertEqual(owner.acquire(name, lambda name=name: name, released.append), name)
        owner.close()
        owner.close()
        self.assertEqual(released, ['audio', 'registry', 'file'])
        self.assertTrue(owner.closed)

    def test_acquisition_failure_unwinds(self):
        owner = SessionLifetime()
        released = []
        owner.acquire('first', lambda: 1, released.append)
        def fail():
            raise RuntimeError('unavailable')
        with self.assertRaisesRegex(RuntimeError, 'unavailable'):
            owner.acquire('second', fail, released.append)
        self.assertEqual(released, [1])
        self.assertTrue(owner.closed)

    def test_release_failure_does_not_skip_other_resources(self):
        owner = SessionLifetime()
        released = []
        owner.acquire('first', lambda: 1, released.append)
        def fail(value):
            released.append(value)
            raise RuntimeError('release failed')
        owner.acquire('second', lambda: 2, fail)
        owner.acquire('third', lambda: 3, released.append)
        with self.assertRaisesRegex(RuntimeError, 'release failed'):
            owner.close()
        self.assertEqual(released, [3, 2, 1])
        owner.close()
        self.assertTrue(owner.closed)

    def test_closed_owner_cannot_acquire(self):
        owner = SessionLifetime()
        owner.close()
        with self.assertRaises(RuntimeError):
            owner.acquire('file', lambda: self.fail('unexpected acquisition'), lambda _: None)

    def test_duplicate_name_cannot_acquire(self):
        owner = SessionLifetime()
        self.addCleanup(owner.close)
        owner.acquire('file', lambda: 1, lambda _: None)
        with self.assertRaises(ValueError):
            owner.acquire('file', lambda: self.fail('unexpected acquisition'), lambda _: None)
        self.assertFalse(owner.closed)


class SharedSessionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.files = FileBroker()
        self.registry = Registry(root / 'registry.db')
        self.addCleanup(self.registry.shutdown)
        self.audio = AudioService()
        self.windows = WindowService()
        self.grants = [Grant('C', ('Documents',), str(root), 3)]

    def session(self, user):
        session = Session(self.files, self.grants, self.registry, self.audio,
                          self.windows, user, 'App')
        self.addCleanup(session.close)
        return session

    def call(self, session, operation, first=0, second=0, data=b''):
        response = wire.PACKET.unpack(session.dispatch(
            wire.packet(operation, session.seq + 1, first, second, data)))
        self.assertEqual(response[4], 0)
        return response[5]

    def test_two_sessions_keep_independent_resources(self):
        first = self.session('Alice')
        second = self.session('Bob')
        file_handle = self.call(second, wire.OPEN, 3, 1, b'C:\\Documents\\second.txt')
        key = self.call(second, registry_wire.CREATE, 3, 0, 'Settings\0'.encode('utf-16-le'))
        stream = self.call(second, audio_wire.OPEN, 44100, 2)
        window = self.call(second, window_wire.CREATE, 8, 6, 'Second\0'.encode('utf-16-le'))
        event = self.call(second, EVENT_CREATE, 0)
        self.call(first, EVENT_CREATE, 1)
        self.call(first, window_wire.CREATE, 8, 6, 'First\0'.encode('utf-16-le'))
        first.close()
        self.assertTrue(first.closed)
        self.assertFalse(second.closed)
        self.assertEqual(self.files.counts(), (1, 1))
        self.assertEqual(self.registry.counts(), (1, 1))
        self.assertEqual(self.audio.counts(), (1, 1, 0))
        self.assertEqual(self.windows.counts()[0:2], (1, 1))
        self.assertEqual(self.call(second, EVENT_WAIT, event), 258)
        self.call(second, EVENT_SET, event)
        self.assertEqual(self.call(second, EVENT_WAIT, event), 0)
        self.call(second, wire.WRITE_FILE, file_handle, 4, b'data')
        self.call(second, registry_wire.CLOSE, key)
        self.call(second, audio_wire.CLOSE, stream)
        self.call(second, window_wire.DESTROY, window)
        second.close()
        self.assertEqual(self.files.counts(), (0, 0))
        self.assertEqual(self.registry.counts(), (0, 0))
        self.assertEqual(self.audio.counts(), (0, 0, 0))
        self.assertEqual(self.windows.counts(), (0, 0, 0))
        self.assertEqual(first.events.counts(), (0, 0))
        self.assertEqual(second.events.counts(), (0, 0))
        with self.assertRaises(ProtocolError):
            second.dispatch(wire.packet(EVENT_WAIT, second.seq + 1, event))

    def test_late_initialization_failure_releases_only_new_session(self):
        first = self.session('Alice')
        original = self.windows.session
        def fail():
            raise RuntimeError('window backend unavailable')
        self.windows.session = fail
        try:
            with self.assertRaisesRegex(RuntimeError, 'unavailable'):
                self.session('Bob')
        finally:
            self.windows.session = original
        self.assertEqual(self.files.counts(), (1, 0))
        self.assertEqual(self.registry.counts(), (1, 0))
        self.assertEqual(self.audio.counts(), (1, 0, 0))
        self.assertEqual(self.windows.counts()[0], 1)
        self.assertEqual(self.call(first, EVENT_WAIT, self.call(first, EVENT_CREATE)), 258)
        first.close()
        self.assertEqual(self.windows.counts(), (0, 0, 0))

    def test_release_failure_still_releases_other_services(self):
        session = self.session('Alice')
        self.call(session, EVENT_CREATE)
        original = self.windows.close_session
        def fail(sid):
            original(sid)
            raise RuntimeError('window teardown reported failure')
        self.windows.close_session = fail
        try:
            with self.assertRaisesRegex(RuntimeError, 'reported failure'):
                session.close()
        finally:
            self.windows.close_session = original
        self.assertTrue(session.closed)
        self.assertEqual(self.files.counts(), (0, 0))
        self.assertEqual(self.registry.counts(), (0, 0))
        self.assertEqual(self.audio.counts(), (0, 0, 0))
        self.assertEqual(self.windows.counts(), (0, 0, 0))
        self.assertEqual(session.events.counts(), (0, 0))
