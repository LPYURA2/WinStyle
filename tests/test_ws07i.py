import unittest,time
from pathlib import Path
from wswindows import WindowService,WindowError,WM_TIMER,WM_CLOSE,Message
from ws07c import broker as gui
from ws07i.embed import prepare,APIS
from wsbroker import ProtocolError
class Clock:
    def __init__(self,step=0):self.now=0;self.step=step
    def __call__(self):
        self.now+=self.step;return self.now
class Timers(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.s=WindowService(clock=self.clock)
        self.sid=self.s.session();self.h=self.s.create(self.sid,'timer',4,4)
        self.addCleanup(self.s.close_session,self.sid)
    def test_deadline_and_peek(self):
        self.s.set_timer(self.sid,self.h,17,0)
        self.clock.now=9999999
        self.assertIsNone(self.s.next_message(self.sid))
        self.clock.now=10000000
        expected=Message(self.h,WM_TIMER,17)
        self.assertEqual(self.s.next_message(self.sid,remove=False),expected)
        self.assertEqual(self.s.next_message(self.sid),expected)
        self.assertIsNone(self.s.next_message(self.sid))
        self.clock.now=20000000
        self.assertEqual(self.s.next_message(self.sid),expected)
    def test_coalescing_and_priority(self):
        self.s.set_timer(self.sid,self.h,1,10)
        self.clock.now=105000000
        self.s.host_close(self.h)
        self.assertEqual(self.s.next_message(self.sid).code,WM_CLOSE)
        self.assertEqual(self.s.next_message(self.sid).code,WM_TIMER)
        self.assertIsNone(self.s.next_message(self.sid))
        self.clock.now=110000000
        self.assertEqual(self.s.next_message(self.sid).code,WM_TIMER)
    def test_replace_cancel(self):
        self.s.set_timer(self.sid,self.h,1,10)
        self.clock.now=9000000
        self.s.set_timer(self.sid,self.h,1,20)
        self.clock.now=10000000
        self.assertIsNone(self.s.next_message(self.sid))
        self.clock.now=29000000
        self.assertEqual(self.s.next_message(self.sid,remove=False).code,WM_TIMER)
        self.assertTrue(self.s.kill_timer(self.sid,self.h,1))
        self.assertFalse(self.s.kill_timer(self.sid,self.h,1))
        self.assertIsNone(self.s.next_message(self.sid))
    def test_scope_and_cleanup(self):
        self.s.set_timer(self.sid,self.h,1,10)
        other=self.s.session()
        try:
            with self.assertRaises(WindowError):self.s.kill_timer(other,self.h,1)
            with self.assertRaises(WindowError):self.s.set_timer(other,self.h,2,10)
            self.clock.now=10000000
            self.assertIsNone(self.s.next_message(other))
        finally:self.s.close_session(other)
        self.s.destroy(self.sid,self.h)
        self.assertEqual(self.s.timer_count(),0)
    def test_real_monotonic(self):
        s=WindowService();sid=s.session();h=s.create(sid,'timer',1,1)
        try:
            s.set_timer(sid,h,1,10)
            time.sleep(.025)
            self.assertEqual(s.next_message(sid).code,WM_TIMER)
        finally:s.close_session(sid)
        self.assertEqual(s.timer_count(),0)
    def test_owned_pe_callback(self):
        s=WindowService(clock=Clock(20_000_000))
        result=gui.run(s,timers=True)
        self.assertEqual(result.remaining,(0,0,0))
        self.assertEqual(s.timer_count(),0)
    def test_crash_cleanup(self):
        s=WindowService(clock=Clock(20_000_000))
        with self.assertRaises(ProtocolError):gui.run(s,'trap',timers=True)
        self.assertEqual(s.counts(),(0,0,0));self.assertEqual(s.timer_count(),0)
    def test_imports(self):
        _,_,_,_,slots,_=prepare(Path('build/ws07i/fixture.exe').read_bytes())
        self.assertEqual(set(slots),set(APIS));self.assertIn('SetTimer',slots)
    def test_timer_profile_exclusive(self):
        with self.assertRaises(ValueError):gui.run(WindowService(),timers=True,shared=True)
