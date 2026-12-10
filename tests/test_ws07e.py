import unittest,struct,os
from pathlib import Path
from wswindows import WindowService,WindowError,WM_PAINT
from ws07c import broker as gui
from ws06b import broker as wire
from ws07e.embed import prepare,APIS
from wsbroker import ProtocolError
from test_ws07d import TestPresenter,x_pixel
class Raster(unittest.TestCase):
    def test_real_pe_block(self):
        r=gui.run(WindowService(),raster=True)
        self.assertEqual(r.remaining,(0,0,0))
        w,h,p=r.snapshot
        expected=bytearray(w*h*4)
        expected[:4]=b'\0\0\xff\xff'
        expected[(3*w+2)*4:(3*w+3)*4]=b'\x56\x34\x12\xff'
        for y in range(3):
            for x in range(4):
                off=((y+1)*w+x+3)*4
                expected[off:off+4]=struct.pack('<I',0xff010203+y*4+x)
        self.assertEqual(p,bytes(expected))
    def test_clipping_and_atomic_invalid(self):
        s=WindowService();sid=s.session();h=s.create(sid,'test',2,2)
        s.blit(sid,h,-1,0,2,1,b'\x01\x02\x03\0\x04\x05\x06\0')
        expected=b'\x04\x05\x06\xff'+b'\0'*12
        self.assertEqual(s.host_snapshot(h)[2],expected)
        with self.assertRaises(WindowError):s.blit(sid,h,0,0,2,2,b'bad')
        self.assertEqual(s.host_snapshot(h)[2],expected)
        s.close_session(sid)
    def test_peek_without_removal(self):
        s=WindowService();sid=s.session();h=s.create(sid,'test',2,2)
        s.invalidate(sid,h)
        self.assertEqual(s.next_message(sid,remove=False).code,WM_PAINT)
        s.invalidate(sid,h)
        self.assertEqual(s.next_message(sid).code,WM_PAINT)
        self.assertIsNone(s.next_message(sid))
        s.close_session(sid)
    def test_invalid_frame(self):
        s=gui.Session(WindowService())
        try:
            with self.assertRaises(ProtocolError):s.dispatch(wire.packet(gui.BLIT,1,1,0,struct.pack('<iiII',0,0,61,1)))
            with self.assertRaises(ProtocolError):s.dispatch(wire.packet(gui.PEEK,1,0,2))
            self.assertEqual(s.seq,0)
        finally:s.close()
    def test_imports(self):
        raw=Path('build/ws07e/fixture.exe').read_bytes()
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
        self.assertIn('SetDIBitsToDevice',APIS)
    def test_crash(self):
        s=WindowService()
        with self.assertRaises(ProtocolError):gui.run(s,'trap',raster=True)
        self.assertEqual(s.counts(),(0,0,0))
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.environ.get('WS_REQUIRE_X11')=='1','X11 display required')
    def test_x11_block(self):
        class BlockPresenter(TestPresenter):
            def detach(self,h):
                if h in self.views:
                    self.pump()
                    top,c,_,_=self.views[h]
                    if top.winfo_ismapped():self.block=x_pixel(c.winfo_id(),3*self.scale,self.scale)
                super().detach(h)
        s=WindowService();p=BlockPresenter(s)
        try:
            r=gui.run(s,adapter=p,raster=True)
            self.assertEqual(r.remaining,(0,0,0))
            self.assertEqual(p.block,0x010203)
        finally:p.close()
