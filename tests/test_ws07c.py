import unittest,struct
from pathlib import Path
from pecheck import Image
from wswindows import WindowService
from wsbroker import ProtocolError
from ws06b import broker as wire
from ws07c.broker import Session,run,CREATE,GETDC,RELEASEDC,PIXEL,DESTROY,DONE
from ws07c.embed import APIS,LIBRARIES,prepare
class GUIAPI(unittest.TestCase):
    def test_real_pe_pixels_and_input(self):
        r=run(WindowService())
        self.assertEqual(r.remaining,(0,0,0))
        w,h,p=r.snapshot
        self.assertEqual((w,h),(8,6))
        expected=bytearray(8*6*4)
        expected[0:4]=b'\0\0\xff\xff'
        expected[(3*8+2)*4:(3*8+3)*4]=b'\x56\x34\x12\xff'
        self.assertEqual(p,bytes(expected))
    def test_crash_cleanup(self):
        s=WindowService()
        with self.assertRaises(ProtocolError):run(s,'trap')
        self.assertEqual(s.counts(),(0,0,0))
        self.assertEqual(run(s).remaining,(0,0,0))
    def test_imports(self):
        raw=Path('build/ws07c/fixture.exe').read_bytes()
        self.assertEqual({(d.lower(),s) for d,s,_,_ in Image(raw).import_slots},{(d,s) for d,ss in LIBRARIES.items() for s in ss})
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
    def test_typed_dc_lifecycle(self):
        svc=WindowService();s=Session(svc)
        try:
            h=wire.PACKET.unpack(s.dispatch(wire.packet(CREATE,1,4,4,'x\0'.encode('utf-16-le'))))[5]
            dc=wire.PACKET.unpack(s.dispatch(wire.packet(GETDC,2,h)))[5]
            self.assertNotEqual(h,dc)
            self.assertEqual(wire.PACKET.unpack(s.dispatch(wire.packet(PIXEL,3,h,0,struct.pack('<II',0,0))))[4],6)
            self.assertEqual(wire.PACKET.unpack(s.dispatch(wire.packet(RELEASEDC,4,h,dc)))[4],0)
            self.assertEqual(wire.PACKET.unpack(s.dispatch(wire.packet(PIXEL,5,dc,0)))[4],6)
            s.dispatch(wire.packet(DESTROY,6,h))
            s.dispatch(wire.packet(DONE,7,42));self.assertTrue(s.done)
        finally:s.close()
    def test_other_session_window(self):
        svc=WindowService();a=Session(svc);b=Session(svc)
        try:
            h=wire.PACKET.unpack(a.dispatch(wire.packet(CREATE,1,2,2,'x\0'.encode('utf-16-le'))))[5]
            self.assertEqual(wire.PACKET.unpack(b.dispatch(wire.packet(GETDC,1,h)))[4],6)
        finally:a.close();b.close()
    def test_bad_frame_and_leaks(self):
        s=Session(WindowService())
        try:
            with self.assertRaises(ProtocolError):s.dispatch(wire.packet(CREATE,2,2,2,'x\0'.encode('utf-16-le')))
            s.dispatch(wire.packet(CREATE,1,2,2,'x\0'.encode('utf-16-le')))
            with self.assertRaises(ProtocolError):s.dispatch(wire.packet(DONE,2,42))
            with self.assertRaises(ProtocolError):s.dispatch(wire.packet(99,2))
        finally:s.close()
    def test_unknown_mode(self):
        with self.assertRaises(ValueError):run(WindowService(),'external.exe')
