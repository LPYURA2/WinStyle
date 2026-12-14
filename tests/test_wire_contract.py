"""Cross-language wire contract and legacy API regression."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
import unittest

from runtime import wire
from runtime.protocol_error import ProtocolError
from ws06b import broker as files
from ws06d import broker as registry
from ws07c import broker as gui
from ws08a import broker as audio
from ws09d import broker as combined
from wsbroker import ProtocolError as LegacyProtocolError

ROOT = Path(__file__).resolve().parents[1]


class WireContractTests(unittest.TestCase):
    def test_native_packet_and_all_operation_numbers(self):
        raw = subprocess.check_output([str(ROOT / 'build/wire_contract')], timeout=5)
        operations = tuple(wire.Operation)
        size = len(operations) * 4
        self.assertEqual(struct.unpack('<' + 'I' * len(operations), raw[:size]),
                         tuple(item.value for item in operations))
        self.assertEqual(raw[size:], wire.packet(wire.Operation.FILE_WRITE, 17,
                         0x1122334455667788, 0x8877665544332211, bytes((0, 1, 2, 255))))
        self.assertEqual(len(raw[size:]), 288)

    def test_wire_independent_of_fixtures(self):
        result = subprocess.run([sys.executable, '-c',
            "import sys; import runtime.wire; "
            "assert not any(n.startswith(('ws06', 'ws07', 'ws08', 'ws09', 'wsbroker')) "
            "for n in sys.modules)"], cwd=ROOT, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_symbols(self):
        self.assertIs(LegacyProtocolError, ProtocolError)
        self.assertIs(files.packet, wire.packet)
        self.assertIs(files.PACKET, wire.PACKET)
        self.assertEqual((files.DONE, registry.DONE, gui.DONE, audio.DONE),
                         (7, 26, 47, 64))
        self.assertEqual(combined.GET_PID, wire.Operation.GET_PID)
        self.assertEqual(combined.EVENT_CLOSE, wire.Operation.EVENT_CLOSE)

    def test_packet_padding_and_bounds(self):
        data = wire.packet(files.OPEN, 1, data=b'x')
        self.assertEqual(len(data), 288)
        self.assertEqual(wire.PACKET.unpack(data)[-1], b'x' + bytes(255))
        for payload in (bytes(257), bytearray(1)):
            with self.assertRaises(ProtocolError):
                wire.packet(files.OPEN, 1, data=payload)

    def test_pipe_roundtrip(self):
        read_fd, write_fd = os.pipe()
        try:
            os.set_blocking(read_fd, False)
            os.set_blocking(write_fd, False)
            data = wire.packet(files.DONE, 1, 42)
            deadline = time.monotonic() + 2
            wire.write_packet(write_fd, data, deadline)
            self.assertEqual(wire.read_packet(read_fd, deadline), data)
        finally:
            os.close(write_fd)
            os.close(read_fd)

    def test_truncated_packet(self):
        read_fd, write_fd = os.pipe()
        try:
            os.write(write_fd, b'partial')
            os.close(write_fd)
            write_fd = None
            with self.assertRaisesRegex(ProtocolError, 'truncated packet'):
                wire.read_packet(read_fd, time.monotonic() + 2)
        finally:
            if write_fd is not None:
                os.close(write_fd)
            os.close(read_fd)

    def test_expired_deadline(self):
        read_fd, write_fd = os.pipe()
        try:
            with self.assertRaisesRegex(ProtocolError, 'deadline'):
                wire.read_packet(read_fd, time.monotonic() - 1)
        finally:
            os.close(write_fd)
            os.close(read_fd)
