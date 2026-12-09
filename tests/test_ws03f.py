import unittest
from pathlib import Path
from pecheck import Image,Rejected
from wsbroker import ProtocolError
from wsresources import ResourceTable
from ws03f.embed import inspect_fixture,APIS
from wsevents import Session,packet,PACKET,CREATE,SET,RESET,WAIT,CLOSE,DONE,MAX_REQUESTS,run

def response(raw):
    return PACKET.unpack(raw)[-2:]

class EventAPI(unittest.TestCase):
    def setUp(self):
        self.table=ResourceTable()
        self.s=Session(self.table)
        self.addCleanup(self.s.close)
    def call(self,op,a=0,b=0):
        return response(self.s.dispatch(packet(op,self.s.seq+1,a,b)))
    def test_real_pe(self):
        self.assertEqual(run().requests,11)
        self.assertEqual(run().remaining,(0,0))
    def test_imports(self):
        raw=Path('build/ws03f/fixture.exe').read_bytes()
        self.assertEqual({symbol for _,symbol,_,_ in Image(raw).import_slots},set(APIS))
        self.assertEqual(set(inspect_fixture(raw)[-1]),set(APIS))
    def test_event_lifecycle(self):
        status,h=self.call(CREATE)
        self.assertEqual(status,0)
        self.assertEqual(self.call(WAIT,h),(0,258))
        self.assertEqual(self.call(SET,h),(0,1))
        self.assertEqual(self.call(WAIT,h),(0,0))
        self.assertEqual(self.call(RESET,h),(0,1))
        self.assertEqual(self.call(WAIT,h),(0,258))
        self.assertEqual(self.call(CLOSE,h),(0,1))
        self.assertEqual(self.call(SET,h),(1,0))
    def test_initial_state(self):
        _,h=self.call(CREATE,1)
        self.assertEqual(self.call(WAIT,h),(0,0))
    def test_foreign_handle(self):
        other=Session(self.table)
        try:
            _,h=self.call(CREATE)
            self.assertEqual(response(other.dispatch(packet(SET,1,h))),(1,0))
            self.assertEqual(self.call(WAIT,h),(0,258))
        finally: other.close()
    def test_cleanup(self):
        self.call(CREATE)
        self.call(CREATE)
        self.s.close()
        self.assertEqual(self.table.counts(),(0,0))
    def test_replay(self):
        self.call(CREATE)
        with self.assertRaisesRegex(ProtocolError,'sequence'):
            self.s.dispatch(packet(CREATE,1))
        self.assertEqual(self.table.counts(),(1,1))
    def test_unknown_op(self):
        with self.assertRaises(ProtocolError):
            self.call(999)
        self.assertEqual(self.s.seq,0)
    def test_invalid_args(self):
        for op,a,b in ((CREATE,2,0),(WAIT,1,1),(DONE,0,0)):
            with self.assertRaises(ProtocolError):
                self.call(op,a,b)
        self.assertEqual(self.table.counts(),(1,0))
    def test_bad_packet(self):
        for raw in (b'',packet(CREATE,1)[:-1],bytes(32)):
            with self.assertRaises(ProtocolError):
                self.s.dispatch(raw)
    def test_budget(self):
        for _ in range(MAX_REQUESTS):
            self.call(WAIT,0)
        with self.assertRaisesRegex(ProtocolError,'session state'):
            self.call(CREATE)
    def test_done(self):
        self.assertEqual(self.call(DONE,42),(0,1))
        with self.assertRaises(ProtocolError):
            self.call(CREATE)
    def test_bad_import(self):
        raw=Path('build/ws03f/fixture.exe').read_bytes()
        bad=raw.replace(b'SetEvent\0',b'BadEvent\0')
        self.assertNotEqual(raw,bad)
        with self.assertRaises(Rejected):
            inspect_fixture(bad)
