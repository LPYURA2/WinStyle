"""Shared handle translation and live service regression."""
from pathlib import Path
import tempfile
import unittest

from runtime.session_handles import EVENT_TAG, HandleKind, SessionHandles
from ws09d.broker import Session, EVENT_CREATE, EVENT_CLOSE, EVENT_WAIT
from ws06b import broker as wire
from ws07c import broker as gui
from ws06d import broker as registry_wire
from ws08a import broker as audio_wire
from wsfiles import FileBroker, Grant
from wsregistry import Registry
from wsaudio import AudioService
from wswindows import WindowService
from wsbroker import ProtocolError


class HandleTableTests(unittest.TestCase):
    def test_wire_encodings_and_type(self):
        handles = SessionHandles()
        for kind, expected in ((HandleKind.FILE, 4), (HandleKind.REGISTRY, 5),
                               (HandleKind.AUDIO, 6), (HandleKind.GUI, 7),
                               (HandleKind.EVENT, EVENT_TAG | 1)):
            public = handles.publish(kind, 1)
            self.assertEqual(public, expected)
            self.assertEqual(handles.resolve(public, kind), 1)
            self.assertEqual(handles.public_for(kind, 1), public)
            for other in HandleKind:
                if other != kind:
                    self.assertEqual(handles.resolve(public, other), 0)

    def test_duplicate_and_invalid_ids(self):
        handles = SessionHandles()
        handles.publish(HandleKind.FILE, 1)
        for kind, identifier in ((HandleKind.FILE, 1), (HandleKind.FILE, 0),
                                 (HandleKind.FILE, 1 << 61),
                                 (HandleKind.EVENT, EVENT_TAG - 1),
                                 (HandleKind.GUI, -1), (HandleKind.AUDIO, True)):
            with self.assertRaises(ProtocolError):
                handles.publish(kind, identifier)
        self.assertEqual(handles.count(HandleKind.FILE), 1)

    def test_gui_stale_translation(self):
        handles = SessionHandles()
        old = handles.publish(HandleKind.GUI, 100)
        handles.remove_backend(HandleKind.GUI, 100)
        new = handles.publish(HandleKind.GUI, 100)
        self.assertNotEqual(old, new)
        self.assertEqual(handles.resolve(old, HandleKind.GUI), 0)
        self.assertEqual(handles.public_for(HandleKind.GUI, 100), new)

    def test_wrong_kind_removal(self):
        handles = SessionHandles()
        public = handles.publish(HandleKind.FILE, 8)
        with self.assertRaises(ProtocolError):
            handles.remove(public, HandleKind.REGISTRY)
        self.assertEqual(handles.resolve(public, HandleKind.FILE), 8)
        handles.remove(public, HandleKind.FILE)
        self.assertEqual(handles.public_for(HandleKind.FILE, 8), 0)

    def test_clear_and_separate_namespaces(self):
        first, second = SessionHandles(), SessionHandles()
        public = first.publish(HandleKind.EVENT, 1)
        self.assertEqual(second.resolve(public, HandleKind.EVENT), 0)
        second.publish(HandleKind.EVENT, 1)
        first.clear()
        self.assertEqual(first.count(HandleKind.EVENT), 0)
        self.assertEqual(second.resolve(public, HandleKind.EVENT), 1)


class LiveHandleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        registry = Registry(root / 'registry.db')
        self.addCleanup(registry.shutdown)
        self.session = Session(FileBroker(), [Grant('C', ('Documents',), str(root), 3)],
                               registry, AudioService(), WindowService(), 'Alice', 'App')
        self.addCleanup(self.session.close)

    def call(self, operation, a=0, b=0, data=b''):
        response = wire.PACKET.unpack(self.session.dispatch(
            wire.packet(operation, self.session.seq + 1, a, b, data)))
        return response[4], response[5]

    def test_all_live_service_kinds(self):
        _, file_handle = self.call(wire.OPEN, 3, 1, b'C:\\Documents\\a')
        _, key = self.call(registry_wire.CREATE, 3, 0, 'Settings\0'.encode('utf-16-le'))
        _, stream = self.call(audio_wire.OPEN, 44100, 2)
        _, window = self.call(gui.CREATE, 8, 6, 'A\0'.encode('utf-16-le'))
        _, event = self.call(EVENT_CREATE)
        self.assertEqual(len({file_handle, key, stream, window, event}), 5)
        for kind in HandleKind:
            self.assertEqual(self.session.handles.count(kind), 1)
        self.assertEqual(self.call(wire.CLOSE_FILE, event)[0], 6)
        self.assertEqual(self.call(EVENT_WAIT, file_handle)[0], 6)
        self.assertEqual(self.call(wire.CLOSE_FILE, file_handle)[0], 0)
        self.assertEqual(self.call(EVENT_CLOSE, event)[0], 0)
        self.assertEqual(self.call(EVENT_WAIT, event)[0], 6)
        self.assertEqual(self.session.handles.count(HandleKind.FILE), 0)
        self.assertEqual(self.session.handles.count(HandleKind.EVENT), 0)
        self.assertEqual(self.session.handles.count(HandleKind.GUI), 1)
        self.session.close()
        self.assertTrue(all(self.session.handles.count(kind) == 0 for kind in HandleKind))

    def test_window_destruction_removes_dependent_dc(self):
        status, window = self.call(gui.CREATE, 8, 6, 'A\0'.encode('utf-16-le'))
        self.assertEqual(status, 0)
        status, dc = self.call(gui.GETDC, window)
        self.assertEqual(status, 0)
        self.assertEqual(self.session.handles.count(HandleKind.GUI), 2)
        self.assertEqual(self.call(gui.DESTROY, window)[0], 0)
        self.assertEqual(self.session.handles.count(HandleKind.GUI), 0)
        self.assertEqual(self.session.handles.resolve(dc, HandleKind.GUI), 0)
        self.assertEqual(self.call(wire.DONE, 42)[0], 0)
