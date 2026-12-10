import tempfile,unittest
from pathlib import Path
from wsregistry import Registry
from wsbroker import ProtocolError
from ws06d.broker import Session,run,packet,PACKET,CREATE,OPEN,SET,QUERY,CLOSE,DONE
from ws06d.embed import prepare,APIS
from pecheck import Image
def w(s):return s.encode('utf-16-le')+b'\0\0'
class RegistryAPI(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.path=Path(t.name)/'registry.db'
        self.r=Registry(self.path);self.addCleanup(self.r.shutdown)
    def test_persistence_real_pe(self):
        self.assertEqual(run(self.r).remaining,(0,0))
        self.r.shutdown()
        r=Registry(self.path)
        try:self.assertEqual(run(r,mode='read').remaining,(0,0))
        finally:r.shutdown()
    def test_crash_cleanup_and_persistence(self):
        with self.assertRaises(ProtocolError):run(self.r,mode='trap')
        self.assertEqual(self.r.counts(),(0,0))
        self.assertEqual(run(self.r,mode='read').remaining,(0,0))
    def test_other_scope(self):
        run(self.r)
        for u,a in [('Bob','App'),('Alice','Other')]:
            with self.assertRaises(ProtocolError):run(self.r,u,a,'read')
            self.assertEqual(self.r.counts(),(0,0))
    def test_handle_rights(self):
        s=Session(self.r,'Alice','App')
        try:
            h=PACKET.unpack(s.dispatch(packet(CREATE,1,3,0,w('key'))))[5]
            s.dispatch(packet(CLOSE,2,h))
            h=PACKET.unpack(s.dispatch(packet(OPEN,3,1,0,w('key'))))[5]
            q=packet(SET,4,h,(4<<32)|4,w('v').ljust(128,b'\0')+b'\0'*4)
            self.assertEqual(PACKET.unpack(s.dispatch(q))[4],5)
        finally:s.close()
    def test_readonly_session(self):
        s=Session(self.r,'Alice','App',writable=False)
        try:self.assertEqual(PACKET.unpack(s.dispatch(packet(CREATE,1,3,0,w('key'))))[4],5)
        finally:s.close()
    def test_bad_frame(self):
        s=Session(self.r,'Alice','App')
        try:
            for q in (packet(CREATE,2,3,0,w('key')),packet(CREATE,1,3,0,b'\x00\xd8\0\0'),packet(SET,1,1,129)):
                with self.assertRaises(ProtocolError):s.dispatch(q)
            self.assertEqual(s.seq,0)
        finally:s.close()
    def test_imports(self):
        raw=Path('build/ws06d/fixture.exe').read_bytes()
        self.assertEqual({(d.lower(),s) for d,s,_,_ in Image(raw).import_slots},{('advapi32.dll',s) for s in APIS})
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
    def test_unknown_mode(self):
        with self.assertRaises(ValueError):run(self.r,mode='external.exe')
