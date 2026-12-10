import os,unittest
from pathlib import Path
from pecheck import Image
from wswindows import WindowService
from ws07c import broker as gui
from ws07h.embed import prepare,LIBRARIES,APIS
from wsbroker import ProtocolError
from test_ws07d import TestPresenter,x_pixel
class Classes(unittest.TestCase):
    def test_guest_callback(self):
        r=gui.run(WindowService(),classes=True)
        self.assertEqual(r.remaining,(0,0,0))
        w,h,p=r.snapshot
        expected=bytearray(w*h*4)
        expected[(3*w+2)*4:(3*w+3)*4]=b'\0\x55\xaa\xff'
        self.assertEqual((w,h,p),(8,6,bytes(expected)))
    def test_imports_and_callback(self):
        raw=Path('build/ws07h/fixture.exe').read_bytes()
        self.assertEqual({(d.lower(),s) for d,s,_,_ in Image(raw).import_slots},{(d,s) for d,ss in LIBRARIES.items() for s in ss})
        _,_,code,span,slots,cb=prepare(raw)
        self.assertTrue(code<=cb<code+span);self.assertEqual(set(slots),set(APIS))
    def test_crash_cleanup(self):
        s=WindowService()
        with self.assertRaises(ProtocolError):gui.run(s,'trap',classes=True)
        self.assertEqual(s.counts(),(0,0,0))
        self.assertEqual(gui.run(s,classes=True).remaining,(0,0,0))
    def test_profile_exclusive(self):
        with self.assertRaises(ValueError):gui.run(WindowService(),classes=True,shared=True)
    @unittest.skipUnless(os.environ.get('DISPLAY') or os.environ.get('WS_REQUIRE_X11')=='1','X11 display required')
    def test_x11_callback_pixels(self):
        s=WindowService();p=TestPresenter(s)
        try:
            self.assertEqual(gui.run(s,adapter=p,classes=True).remaining,(0,0,0))
            self.assertEqual(p.readback,(0xaa5500,0))
        finally:p.close()
