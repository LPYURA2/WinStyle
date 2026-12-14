"""Native transport contract tests using an ordinary host process."""
from pathlib import Path
import subprocess
import unittest

from runtime import wire

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / 'build/native_transport'
FIRST = wire.packet(wire.Operation.GET_PID, 1)
SECOND = wire.packet(wire.Operation.EVENT_WAIT, 2, 9)
REPLY = wire.packet(wire.Operation.GET_PID, 1, 0, 1234)
WAIT_REPLY = wire.packet(wire.Operation.EVENT_WAIT, 2, 0, 258)


class NativeTransportTests(unittest.TestCase):
    def invoke(self, mode, responses, expected_requests):
        process = subprocess.run(
            [str(PROBE), mode], input=responses, capture_output=True, timeout=5)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stdout, expected_requests)

    def test_roundtrip(self):
        self.invoke('normal', REPLY + WAIT_REPLY, FIRST + SECOND)

    def test_service_error_does_not_break_channel(self):
        denied = wire.packet(wire.Operation.GET_PID, 1, 5, 1234)
        self.invoke('service-error', denied + WAIT_REPLY, FIRST + SECOND)

    def test_bad_reply_headers_poison_channel(self):
        for offset in (0, 4, 8, 12):
            with self.subTest(offset=offset):
                changed = bytearray(REPLY)
                changed[offset] ^= 0x80
                self.invoke('invalid', bytes(changed) + WAIT_REPLY, FIRST)

    def test_status_out_of_range(self):
        response = wire.packet(wire.Operation.GET_PID, 1, 65536, 1234)
        self.invoke('invalid', response + WAIT_REPLY, FIRST)

    def test_truncated_reply(self):
        self.invoke('invalid', REPLY[:-1], FIRST)

    def test_budget_does_not_send_an_extra_request(self):
        self.invoke('budget', REPLY + WAIT_REPLY, FIRST)

    def test_eof_poison_channel(self):
        self.invoke('invalid', b'', FIRST)
