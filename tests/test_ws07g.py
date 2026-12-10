import os,struct,unittest
from wswindows import WindowService
from ws07c import broker as gui
from ws06b import broker as wire
from wsbroker import ProtocolError
from test_ws07d import TestPresenter,x_pixel

class RecordingService(WindowService):
    def __init__(self):
        super().__init__();self.frames=[]
    def blit(self,s,h,x,y,w,height,data):
        super().blit(s,h,x,y,w,height,data)
        self.frames.append(self.host_snapshot(h)[2])

class SharedFrames(unittest.TestCase):
    def test_two_frames(self):
        s=RecordingService();r=gui.run(s,shared=True)
        self.assertEqual(r.remaining,(0,0,0));self.assertEqual(len(s.frames),2)
        first=b''.join(struct.pack('<I',0xff010203+n) for n in range(64000))
        second=struct.pack('<I',0xffaabbcc)+first[4:-4]+struct.pack('<I',0xff112233)
        self.assertEqual(s.frames,[first,second]);self.assertEqual(r.snapshot,(320,200,second))
        self.assertLess(r.requests,40)
    def test_unpublished_and_invalid(self):
        s=WindowService();area=bytearray(gui.SHARED_SIZE);p=gui.Session(s,shared=area)
        try:
            h=wire.PACKET.unpack(p.dispatch(wire.packet(gui.CREATE,1,2,2,'x\0'.encode('utf-16-le'))))[5]
            dc=wire.PACKET.unpack(p.dispatch(wire.packet(gui.GETDC,2,h)))[5]
            area[:16]=b'\x03\x02\x01\0'*4
            self.assertEqual(s.host_snapshot(h//2)[2],bytes(16))
            header=struct.pack('<iiII',0,0,2,2)
            with self.assertRaises(ProtocolError):p.dispatch(wire.packet(gui.SHARED_PRESENT,3,dc,0,struct.pack('<iiII',0,0,321,1)))
            self.assertEqual(wire.PACKET.unpack(p.dispatch(wire.packet(gui.SHARED_PRESENT,3,h,0,header)))[4],6)
            self.assertEqual(s.host_snapshot(h//2)[2],bytes(16))
            p.dispatch(wire.packet(gui.SHARED_PRESENT,4,dc,0,header))
            area[:16]=b'\0'*16
            self.assertEqual(s.host_snapshot(h//2)[2],b'\x03\x02\x01\xff'*4)
        finally:p.close()
    def test_disabled(self):
        p=gui.Session(WindowService())
        try:
            with self.assertRaises(ProtocolError):p.dispatch(wire.packet(gui.SHARED_PRESENT,1,1,0,struct.pack('<iiII',0,0,1,1)))
        finally:p.close()
    def test_crash_and_fd_cleanup(self):
        s=RecordingService()
        before=len(os.listdir('/proc/self/fd'))
        with self.assertRaises(ProtocolError):gui.run(s,'trap',shared=True)
        self.assertEqual(s.counts(),(0,0,0));self.assertEqual(len(s.frames),1)
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)
        self.assertEqual(gui.run(s,shared=True).remaining,(0,0,0))
        self.assertEqual(len(os.listdir('/proc/self/fd')),before)
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.environ.get('WS_REQUIRE_X11')=='1','X11 display required')
    def test_x11_two_frames(self):
        class FramePresenter(TestPresenter):
            def after_request(self,session,op,a,b):
                super().after_request(session,op,a,b)
                if op==gui.SHARED_PRESENT:
                    canvas=self.views[session.dcs[a]][1]
                    self.colors.append((x_pixel(canvas.winfo_id(),0,0),x_pixel(canvas.winfo_id(),319,199)))
        s=WindowService();p=FramePresenter(s);p.scale=1;p.colors=[]
        try:
            r=gui.run(s,adapter=p,shared=True)
            self.assertEqual(r.remaining,(0,0,0))
            self.assertEqual(p.colors,[(0x010203,0x010203+63999),(0xaabbcc,0x112233)])
        finally:p.close()
