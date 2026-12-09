import os
import struct
import subprocess
import time
import unittest
from wsbroker import (CHILD, FRAME, MAGIC, VERSION, GET_PID, ProtocolError,
                      frame, decode, answer, read_exact, run)

class Broker(unittest.TestCase):
    def test_guest_calls_broker(self):
        r=run()
        self.assertGreater(r.child_pid,0)
        self.assertEqual(r.value,r.child_pid+7)
        self.assertEqual(r.requests,1)
    def test_repeated(self):
        for _ in range(3):
            r=run()
            self.assertEqual(r.value,r.child_pid+7)
    def test_valid_request(self):
        self.assertEqual(decode(answer(frame(GET_PID),123)),123)
    def test_unknown_operation(self):
        with self.assertRaisesRegex(ProtocolError,'unknown operation'):
            answer(frame(2),123)
    def test_wrong_magic(self):
        with self.assertRaisesRegex(ProtocolError,'frame header'):
            answer(FRAME.pack(0,VERSION,GET_PID),123)
    def test_wrong_version(self):
        with self.assertRaisesRegex(ProtocolError,'frame header'):
            answer(FRAME.pack(MAGIC,2,GET_PID),123)
    def test_frame_sizes(self):
        for raw in (b'',frame(1)[:-1],frame(1)+b'\0',bytearray(frame(1))):
            with self.subTest(raw=raw),self.assertRaisesRegex(ProtocolError,'frame size'):
                answer(raw,123)
    def test_bad_identity(self):
        for pid in (0,-1,True,2**32-1):
            with self.subTest(pid=pid),self.assertRaisesRegex(ProtocolError,'child identity'):
                answer(frame(GET_PID),pid)
    def test_truncated_pipe(self):
        r,w=os.pipe()
        try:
            os.write(w,b'abc')
            os.close(w)
            w=None
            with self.assertRaisesRegex(ProtocolError,'truncated frame'):
                read_exact(r,FRAME.size,time.monotonic()+1)
        finally:
            os.close(r)
            if w is not None: os.close(w)
    def test_deadline(self):
        r,w=os.pipe()
        try:
            with self.assertRaisesRegex(ProtocolError,'deadline'):
                read_exact(r,FRAME.size,time.monotonic()+0.05)
        finally:
            os.close(r)
            os.close(w)
    def test_child_rejects_bad_response(self):
        result=subprocess.run([str(CHILD)],input=FRAME.pack(MAGIC,2,123),
                              capture_output=True,timeout=5)
        self.assertEqual(result.returncode,73)
        self.assertEqual(result.stdout,frame(GET_PID))
    def test_child_rejects_eof(self):
        result=subprocess.run([str(CHILD)],input=b'',capture_output=True,timeout=5)
        self.assertEqual(result.returncode,73)
        self.assertEqual(result.stdout,frame(GET_PID))
