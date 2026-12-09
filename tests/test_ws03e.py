import unittest
from concurrent.futures import ThreadPoolExecutor
from wsresources import ResourceTable, ResourceError, READ, SIGNAL, ALL, MAX_ID

class Resources(unittest.TestCase):
    def setUp(self):
        self.t=ResourceTable(capacity=8)
        self.a=self.t.open_session()
        self.b=self.t.open_session()
    def test_event(self):
        h=self.t.create_event(self.a)
        self.assertFalse(self.t.query(self.a,h))
        self.t.set(self.a,h,True)
        self.assertTrue(self.t.query(self.a,h))
        self.t.set(self.a,h,False)
        self.assertFalse(self.t.query(self.a,h))
    def test_foreign(self):
        h=self.t.create_event(self.a)
        for action in (lambda:self.t.query(self.b,h),lambda:self.t.set(self.b,h,True),
                       lambda:self.t.close(self.b,h),lambda:self.t.duplicate(self.b,h,READ)):
            with self.assertRaisesRegex(ResourceError,'foreign'):
                action()
        self.assertFalse(self.t.query(self.a,h))
    def test_read_only(self):
        h=self.t.create_event(self.a,rights=READ)
        self.assertFalse(self.t.query(self.a,h))
        with self.assertRaisesRegex(ResourceError,'access denied'):
            self.t.set(self.a,h,True)
    def test_signal_only(self):
        h=self.t.create_event(self.a,rights=SIGNAL)
        self.t.set(self.a,h,True)
        with self.assertRaisesRegex(ResourceError,'access denied'):
            self.t.query(self.a,h)
    def test_duplicate_shared_state(self):
        h=self.t.create_event(self.a)
        d=self.t.duplicate(self.a,h,READ)
        self.t.set(self.a,h,True)
        self.assertTrue(self.t.query(self.a,d))
        self.t.close(self.a,h)
        self.assertTrue(self.t.query(self.a,d))
    def test_no_escalation(self):
        h=self.t.create_event(self.a,rights=READ)
        with self.assertRaisesRegex(ResourceError,'access denied'):
            self.t.duplicate(self.a,h,ALL)
        self.assertEqual(self.t.counts(),(2,1))
    def test_no_reuse(self):
        h=self.t.create_event(self.a)
        self.t.close(self.a,h)
        d=self.t.create_event(self.a)
        self.assertNotEqual(h,d)
        with self.assertRaisesRegex(ResourceError,'invalid handle'):
            self.t.query(self.a,h)
    def test_session_cleanup(self):
        h=self.t.create_event(self.a)
        self.t.duplicate(self.a,h,READ)
        d=self.t.create_event(self.b,signaled=True)
        self.t.close_session(self.a)
        self.assertEqual(self.t.counts(),(1,1))
        self.assertTrue(self.t.query(self.b,d))
        with self.assertRaisesRegex(ResourceError,'unknown session'):
            self.t.create_event(self.a)
        self.assertNotEqual(self.a,self.t.open_session())
    def test_handle_budget(self):
        for _ in range(8):
            self.t.create_event(self.a)
        with self.assertRaisesRegex(ResourceError,'handle budget'):
            self.t.create_event(self.b)
        self.t.close_session(self.a)
        self.t.create_event(self.b)
        self.assertEqual(self.t.counts(),(1,1))
    def test_session_budget(self):
        for _ in range(6):
            self.t.open_session()
        with self.assertRaisesRegex(ResourceError,'session budget'):
            self.t.open_session()
    def test_invalid_rights(self):
        for rights in (0,-1,4,True,None):
            with self.subTest(rights=rights),self.assertRaises(ResourceError):
                self.t.create_event(self.a,rights=rights)
        self.assertEqual(self.t.counts(),(2,0))
    def test_invalid_types(self):
        for sid in (True,[],None):
            with self.assertRaises(ResourceError):
                self.t.create_event(sid)
        h=self.t.create_event(self.a)
        for bad in (True,[],None):
            with self.assertRaises(ResourceError):
                self.t.query(self.a,bad)
        with self.assertRaises(ResourceError):
            self.t.set(self.a,h,1)
    def test_handle_exhaustion(self):
        self.t._next_handle=MAX_ID
        self.assertEqual(self.t.create_event(self.a),MAX_ID)
        with self.assertRaisesRegex(ResourceError,'exhaustion'):
            self.t.create_event(self.a)
        self.assertEqual(self.t.counts(),(2,1))
    def test_session_exhaustion(self):
        self.t._next_session=MAX_ID
        self.assertEqual(self.t.open_session(),MAX_ID)
        with self.assertRaisesRegex(ResourceError,'exhaustion'):
            self.t.open_session()
    def test_parallel(self):
        t=ResourceTable(capacity=128)
        def worker(n):
            sid=t.open_session()
            try:
                h=t.create_event(sid,signaled=bool(n%2))
                self.assertEqual(t.query(sid,h),bool(n%2))
                return h
            finally:
                t.close_session(sid)
        with ThreadPoolExecutor(max_workers=8) as pool:
            handles=list(pool.map(worker,range(128)))
        self.assertEqual(len(set(handles)),128)
        self.assertEqual(t.counts(),(0,0))
