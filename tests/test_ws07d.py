import os
import unittest
import ctypes as C
import ctypes.util
from wswindows import WindowService,WM_SETFOCUS,WM_KEYDOWN,WM_LBUTTONDOWN
from ws07c import broker as gui
from ws07d.host import Presenter,rgb_bytes
from wsbroker import ProtocolError

def x_pixel(window,x,y):
    # X server readback of the mapped canvas, independent of Tk image data.
    lib=C.CDLL(ctypes.util.find_library('X11'))
    signatures={
        'XOpenDisplay':([C.c_char_p],C.c_void_p),
        'XGetImage':([C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int],C.c_void_p),
        'XGetPixel':([C.c_void_p,C.c_int,C.c_int],C.c_ulong),
        'XDestroyImage':([C.c_void_p],C.c_int),
        'XCloseDisplay':([C.c_void_p],C.c_int)}
    for n,(args,result) in signatures.items():
        fn=getattr(lib,n);fn.argtypes=args;fn.restype=result
    d=lib.XOpenDisplay(None)
    if not d:raise RuntimeError('X display')
    try:
        im=lib.XGetImage(d,window,x,y,1,1,C.c_ulong(-1).value,2)
        if not im:raise RuntimeError('XGetImage')
        try:return lib.XGetPixel(im,0,0)&0xffffff
        finally:lib.XDestroyImage(im)
    finally:lib.XCloseDisplay(d)

class PixelConversion(unittest.TestCase):
    def test_bgra_to_rgb(self):
        self.assertEqual(rgb_bytes(b'\x56\x34\x12\xff\0\0\xff\0'),b'\x12\x34\x56\xff\0\0')
        with self.assertRaises(ValueError):rgb_bytes(b'x')

class TestPresenter(Presenter):
    def __init__(self,service):
        super().__init__(service);self.readback=None
    def show(self,h,visible):
        super().show(h,visible)
        if visible:
            _,canvas,_,_=self.views[h]
            # Test-host generated Tk events; no guest injection API.
            if not canvas.focus_get()==canvas:canvas.focus_force();self.pump()
            canvas.event_generate('<FocusIn>')
            canvas.event_generate('<KeyPress>',keysym='a')
            canvas.event_generate('<ButtonPress-1>',x=self.scale,y=2*self.scale)
            self.pump()
    def detach(self,h):
        if h in self.views:
            # The broker has already released its service window. The mapped
            # X canvas still holds the last presented frame.
            top,canvas,_,_=self.views[h]
            self.pump()
            if top.winfo_ismapped():
                self.readback=(x_pixel(canvas.winfo_id(),2*self.scale,3*self.scale),
                               x_pixel(canvas.winfo_id(),0,0))
        super().detach(h)

@unittest.skipUnless(os.environ.get('DISPLAY') or os.environ.get('WS_REQUIRE_X11')=='1','X11 display required')
class HostWindows(unittest.TestCase):
    def setUp(self):
        self.s=WindowService();self.p=Presenter(self.s);self.addCleanup(self.p.close)
    def test_mapped_window_pixels(self):
        sid=self.s.session();self.addCleanup(self.s.close_session,sid)
        h=self.s.create(sid,'test',8,6)
        self.s.show(sid,h);self.p.show(h,True)
        self.s.fill(sid,h,2,3,1,1,0x123456);self.p.present(h)
        top,c,_,_=self.p.views[h]
        self.assertTrue(top.winfo_ismapped())
        self.assertEqual(x_pixel(c.winfo_id(),2*self.p.scale,3*self.p.scale),0x123456)
        self.p.show(h,False);self.assertFalse(top.winfo_ismapped())
    def test_host_input(self):
        sid=self.s.session();self.addCleanup(self.s.close_session,sid)
        h=self.s.create(sid,'test',8,6);self.s.show(sid,h);self.p.show(h,True)
        c=self.p.views[h][1];c.event_generate('<FocusIn>')
        c.event_generate('<KeyPress>',keysym='a')
        c.event_generate('<ButtonPress-1>',x=self.p.scale,y=2*self.p.scale)
        self.p.pump()
        self.assertEqual([self.s.next_message(sid).code for _ in range(3)],[WM_SETFOCUS,WM_KEYDOWN,WM_LBUTTONDOWN])
    def test_owned_pe_window(self):
        p=TestPresenter(self.s)
        try:
            r=gui.run(self.s,adapter=p)
            self.assertEqual(r.remaining,(0,0,0));self.assertEqual(p.readback,(0x123456,0xff0000))
            self.assertFalse(p.views)
        finally:p.close()
    def test_owned_pe_crash_cleanup(self):
        p=TestPresenter(self.s)
        try:
            with self.assertRaises(ProtocolError):gui.run(self.s,'trap',adapter=p)
            self.assertFalse(p.views);self.assertEqual(self.s.counts(),(0,0,0))
        finally:p.close()
