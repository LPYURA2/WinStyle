import os,struct,unittest
from wswindows import WindowService
from ws07c import broker as gui
from ws06b import broker as wire
from wsbroker import ProtocolError
from test_ws07d import TestPresenter,x_pixel

class Frames(unittest.TestCase):
    def setUp(self):
        self.s=WindowService()
    def test_real_pe_full_frame(self):
        r=gui.run(self.s,frame=True)
        self.assertEqual(r.remaining,(0,0,0))
        w,h,p=r.snapshot
        self.assertEqual((w,h),(320,200))
        expected=b''.join(struct.pack('<I',0xff010203+n) for n in range(64000))
        self.assertEqual(p,expected)
        self.assertGreater(r.requests,1000)
    def staged(self):
        s=gui.Session(self.s,frame=True)
        self.addCleanup(s.close)
        h=wire.PACKET.unpack(s.dispatch(wire.packet(gui.CREATE,1,320,200,'frame\0'.encode('utf-16-le'))))[5]
        dc=wire.PACKET.unpack(s.dispatch(wire.packet(gui.GETDC,2,h)))[5]
        s.dispatch(wire.packet(gui.FRAME_BEGIN,3,dc,0,struct.pack('<iiII',0,0,320,200)))
        return s,h,dc
    def test_partial_not_visible(self):
        s,h,dc=self.staged()
        s.dispatch(wire.packet(gui.FRAME_CHUNK,4,dc,0,b'\x11'*256))
        self.assertEqual(self.s.host_snapshot(h//2)[2],bytes(256000))
        with self.assertRaises(ProtocolError):s.dispatch(wire.packet(gui.FRAME_COMMIT,5,dc))
        self.assertEqual(self.s.host_snapshot(h//2)[2],bytes(256000))
        s.close();self.assertEqual(self.s.counts(),(0,0,0))
    def test_reject_out_of_order(self):
        s,h,dc=self.staged()
        for q in (wire.packet(gui.FRAME_CHUNK,4,dc,256,b'x'*256),
                  wire.packet(gui.FRAME_CHUNK,4,dc+2,0,b'x'*256),
                  wire.packet(gui.DESTROY,4,h)):
            with self.assertRaises(ProtocolError):s.dispatch(q)
        self.assertEqual(s.seq,3)
        self.assertEqual(len(s.pending[-1]),0)
    def test_frame_disabled(self):
        s=gui.Session(self.s)
        try:
            with self.assertRaises(ProtocolError):s.dispatch(wire.packet(gui.FRAME_BEGIN,1,1,0,struct.pack('<iiII',0,0,320,200)))
        finally:s.close()
    def test_crash_cleanup(self):
        with self.assertRaises(ProtocolError):gui.run(self.s,'trap',frame=True)
        self.assertEqual(self.s.counts(),(0,0,0))
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.environ.get('WS_REQUIRE_X11')=='1','X11 display required')
    def test_x11_frame(self):
        class FramePresenter(TestPresenter):
            def detach(self,h):
                if h in self.views:
                    self.pump()
                    top,c,_,_=self.views[h]
                    if top.winfo_ismapped():
                        self.frame_pixels=(x_pixel(c.winfo_id(),0,0),x_pixel(c.winfo_id(),319,199))
                super().detach(h)
        p=FramePresenter(self.s)
        # Native-sized frame so that it fits the Xvfb screen.
        p.scale=1
        try:
            r=gui.run(self.s,adapter=p,frame=True)
            self.assertEqual(r.remaining,(0,0,0))
            self.assertEqual(p.frame_pixels,(0x010203,0x010203+63999))
        finally:p.close()
