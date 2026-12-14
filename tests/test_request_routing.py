"""Common envelope and routing regression tests."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from runtime.request_routing import decode_request
from ws09a.broker import SERVICE_ROUTES
from ws09d.broker import Session, EVENT_CREATE, EVENT_CLOSE, GET_PID
from ws06b import broker as wire
from ws06d import broker as registry_wire
from ws08a import broker as audio_wire
from ws07c import broker as window_wire
from wsfiles import FileBroker, Grant
from wsregistry import Registry
from wsaudio import AudioService
from wswindows import WindowService
from wsbroker import ProtocolError


class EnvelopeTests(unittest.TestCase):
    def decode(self, raw, **overrides):
        state = dict(closed=False, done=False, sequence=0, request_limit=64)
        state.update(overrides)
        return decode_request(raw, **state)

    def test_decoded_request_immutable(self):
        request = self.decode(wire.packet(wire.OPEN, 1, 3, 1, b'path'))
        self.assertEqual((request.operation, request.sequence, request.first, request.second),
                         (wire.OPEN, 1, 3, 1))
        self.assertEqual(request.payload[:4], b'path')
        with self.assertRaises(FrozenInstanceError):
            request.sequence = 2

    def test_invalid_envelopes(self):
        raw = wire.packet(wire.OPEN, 1)
        for candidate in (raw[:-1], bytearray(raw), b'\0' + raw[1:],
                          wire.packet(wire.OPEN, 2)):
            with self.subTest(candidate_type=type(candidate)), self.assertRaises(ProtocolError):
                self.decode(candidate)

    def test_state_and_budget(self):
        raw = wire.packet(wire.OPEN, 1)
        for overrides in (dict(closed=True), dict(done=True),
                          dict(sequence=64, request_limit=64)):
            with self.assertRaisesRegex(ProtocolError, 'state'):
                self.decode(raw, **overrides)

    def test_exact_backend_contract(self):
        self.assertEqual(len(SERVICE_ROUTES), 17)
        self.assertNotIn(wire.DONE, SERVICE_ROUTES)
        self.assertNotIn(registry_wire.DONE, SERVICE_ROUTES)
        self.assertNotIn(audio_wire.DONE, SERVICE_ROUTES)
        self.assertEqual(SERVICE_ROUTES[wire.OPEN].backend, 'file')
        self.assertEqual(SERVICE_ROUTES[registry_wire.CLOSE].tag, 1)
        self.assertTrue(SERVICE_ROUTES[audio_wire.CLOSE].closes_handle)


class RoutingTests(unittest.TestCase):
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
        return wire.PACKET.unpack(self.session.dispatch(
            wire.packet(operation, self.session.seq + 1, a, b, data)))

    def test_single_envelope_decode_per_request(self):
        from runtime.request_routing import decode_request
        self.session.pid = 1234
        with patch('ws09a.broker.decode_request', wraps=decode_request) as decoder:
            self.assertEqual(self.call(GET_PID)[5], 1234)
            self.assertEqual(self.call(EVENT_CREATE)[4], 0)
            self.assertEqual(self.call(window_wire.CREATE, 8, 6, 'A\0'.encode('utf-16-le'))[4], 0)
            self.assertEqual(self.call(wire.OPEN, 3, 1, b'C:\\Documents\\a')[4], 0)
            self.assertEqual(decoder.call_count, 4)

    def test_bad_envelope_has_no_backend_effect(self):
        before = (self.session.file.seq, self.session.reg.seq,
                  self.session.audio.seq, self.session.gui.seq)
        for operation in (wire.OPEN, registry_wire.CREATE, audio_wire.OPEN,
                          window_wire.CREATE, GET_PID, EVENT_CREATE):
            with self.assertRaises(ProtocolError):
                self.session.dispatch(wire.packet(operation, 2))
        self.assertEqual(self.session.seq, 0)
        self.assertEqual(before, (self.session.file.seq, self.session.reg.seq,
                                  self.session.audio.seq, self.session.gui.seq))

    def test_completion_checks_all_resource_types(self):
        event = self.call(EVENT_CREATE)[5]
        window = self.call(window_wire.CREATE, 8, 6, 'A\0'.encode('utf-16-le'))[5]
        handle = self.call(wire.OPEN, 3, 1, b'C:\\Documents\\a')[5]
        for message, operation, resource in (
            ('event leak', EVENT_CLOSE, event),
            ('GUI resource leak', window_wire.DESTROY, window),
            ('result or leaked handle', wire.CLOSE_FILE, handle),
        ):
            previous = self.session.seq
            with self.assertRaisesRegex(ProtocolError, message):
                self.call(wire.DONE, 42)
            self.assertEqual(self.session.seq, previous)
            self.assertEqual(self.call(operation, resource)[4], 0)
        self.assertEqual(self.call(wire.DONE, 42)[4], 0)
        self.assertTrue(self.session.done)
        with self.assertRaisesRegex(ProtocolError, 'state'):
            self.call(EVENT_CREATE)

    def test_unknown_operations_do_not_advance_sequence(self):
        for operation in (0, registry_wire.DONE, audio_wire.DONE, window_wire.DONE, 999):
            with self.assertRaises(ProtocolError):
                self.call(operation)
        self.assertEqual(self.session.seq, 0)
