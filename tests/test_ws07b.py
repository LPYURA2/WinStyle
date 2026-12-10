import unittest,struct
from wswindows import *
class Windows(unittest.TestCase):
    def setUp(self):
        self.b=WindowService();self.s=self.b.session();self.addCleanup(self.b.close_session,self.s)
        self.h=self.b.create(self.s,'Документы',4,3)
    def test_pixel_surface_clipping(self):
        self.b.fill(self.s,self.h,-1,1,3,5,0x123456)
        w,h,data=self.b.host_snapshot(self.h)
        self.assertEqual((w,h,len(data)),(4,3,48))
        p=struct.pack('<I',0xff123456)
        self.assertEqual(data,b'\0'*16+(p*2+b'\0'*8)*2)
    def test_snapshot_immutable(self):
        _,_,old=self.b.host_snapshot(self.h)
        self.b.fill(self.s,self.h,0,0,1,1,0xffffff)
        self.assertEqual(old,b'\0'*48)
    def test_paint_coalescing(self):
        self.b.invalidate(self.s,self.h);self.b.invalidate(self.s,self.h)
        self.assertEqual(self.b.next_message(self.s),Message(self.h,WM_PAINT))
        self.assertIsNone(self.b.next_message(self.s))
        self.b.invalidate(self.s,self.h)
        self.assertEqual(self.b.next_message(self.s).code,WM_PAINT)
    def test_resize_preserves_pixels(self):
        self.b.fill(self.s,self.h,1,1,1,1,0xabcdef)
        self.b.resize(self.s,self.h,6,2)
        w,h,data=self.b.host_snapshot(self.h)
        self.assertEqual((w,h,len(data)),(6,2,48))
        self.assertEqual(data[28:32],b'\xef\xcd\xab\xff')
        self.assertEqual(self.b.next_message(self.s),Message(self.h,WM_SIZE,0,6|(2<<16)))
        self.assertEqual(self.b.next_message(self.s).code,WM_PAINT)
    def test_focus_keyboard_mouse(self):
        with self.assertRaises(WindowError):self.b.host_focus(self.h)
        self.b.show(self.s,self.h);self.b.host_focus(self.h)
        self.b.host_key(self.h,65,True);self.b.host_key(self.h,65,False)
        self.b.host_mouse(self.h,2,1,WM_LBUTTONDOWN)
        self.assertEqual([self.b.next_message(self.s) for _ in range(4)],
            [Message(self.h,WM_SETFOCUS),Message(self.h,WM_KEYDOWN,65),Message(self.h,WM_KEYUP,65),Message(self.h,WM_LBUTTONDOWN,0,2|(1<<16))])
    def test_focus_transfer(self):
        other=self.b.session()
        try:
            h=self.b.create(other,'Other',2,2)
            self.b.show(self.s,self.h);self.b.host_focus(self.h)
            self.b.show(other,h);self.b.host_focus(h)
            self.assertEqual(self.b.next_message(self.s).code,WM_SETFOCUS)
            self.assertEqual(self.b.next_message(self.s).code,WM_KILLFOCUS)
            with self.assertRaises(WindowError):self.b.host_key(self.h,65,True)
            self.assertEqual(self.b.next_message(other).code,WM_SETFOCUS)
        finally:self.b.close_session(other)
    def test_cross_session_denied(self):
        other=self.b.session()
        try:
            for op in (lambda:self.b.destroy(other,self.h),lambda:self.b.fill(other,self.h,0,0,1,1,0),lambda:self.b.show(other,self.h)):
                with self.assertRaises(WindowError):op()
        finally:self.b.close_session(other)
    def test_destroy_and_close(self):
        self.b.host_close(self.h)
        self.assertEqual(self.b.next_message(self.s).code,WM_CLOSE)
        self.b.invalidate(self.s,self.h);self.b.destroy(self.s,self.h)
        self.assertEqual(self.b.counts(),(1,0,0));self.assertIsNone(self.b.next_message(self.s))
        with self.assertRaises(WindowError):self.b.host_snapshot(self.h)
    def test_session_cleanup(self):
        other=self.b.session();h=self.b.create(other,'Other',10,10)
        self.b.show(other,h);self.b.host_focus(h);self.b.close_session(other)
        self.assertEqual(self.b.counts(),(1,1,48))
        with self.assertRaises(WindowError):self.b.host_key(h,65,True)
    def test_message_limit_atomic(self):
        for _ in range(MAX_MESSAGES):self.b.host_close(self.h)
        with self.assertRaises(WindowError):self.b.resize(self.s,self.h,5,5)
        self.assertEqual(self.b.host_snapshot(self.h)[:2],(4,3))
        self.b.next_message(self.s);self.b.next_message(self.s)
        self.b.resize(self.s,self.h,5,5)
    def test_bad_arguments(self):
        for wh in [(0,1),(MAX_SIDE+1,1),(True,1),(-1,4)]:
            with self.assertRaises(WindowError):self.b.create(self.s,'bad',*wh)
        with self.assertRaises(WindowError):self.b.fill(self.s,self.h,0,0,-1,1,0)
        with self.assertRaises(WindowError):self.b.host_mouse(self.h,4,0,WM_MOUSEMOVE)
    def test_budget(self):
        with self.assertRaises(WindowError):self.b.create(self.s,'large',4096,4096)
        self.assertEqual(self.b.counts(),(1,1,48))
