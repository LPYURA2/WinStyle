import tempfile,unittest
from pathlib import Path
from wsfiles import FileBroker,Grant
from wsregistry import Registry
from wsbroker import ProtocolError
from ws07a.broker import Session,run
from ws07a.embed import prepare,APIS,LIBRARIES
from ws06b import broker as f
from ws06d import broker as r
from pecheck import Image
class UnifiedServices(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        root=Path(t.name);self.docs=root/'Documents';self.docs.mkdir()
        self.projects=root/'Projects';self.projects.mkdir()
        runtime=root/'Runtime';runtime.mkdir()
        (self.projects/'native.txt').write_bytes(b'native file')
        (runtime/'engine.dll').write_bytes(b'engine')
        self.grants=[Grant('C',('Documents',),str(self.docs),3),Grant('D',('Projects',),str(self.projects),3),Grant('C',('WinStyle','Runtime'),str(runtime),1)]
        self.files=FileBroker();self.registry=Registry(root/'registry.db');self.addCleanup(self.registry.shutdown)
    def test_real_pe(self):
        result=run(self.files,self.grants,self.registry)
        self.assertEqual(result.file_remaining,(0,0));self.assertEqual(result.registry_remaining,(0,0))
        self.assertEqual((self.docs/'project.txt').read_bytes(),b'WinStyle project')
        s=self.registry.session('Alice','App');h=self.registry.open(s,r'Software\Settings')
        self.assertEqual(self.registry.query(s,h,'Number'),(4,b'*\0\0\0'));self.registry.close_session(s)
    def test_crash_cleanup_both(self):
        with self.assertRaises(ProtocolError):run(self.files,self.grants,self.registry,mode='trap')
        self.assertEqual(self.files.counts(),(0,0));self.assertEqual(self.registry.counts(),(0,0))
        s=self.registry.session('Alice','App');h=self.registry.open(s,r'Software\Settings')
        self.assertEqual(self.registry.query(s,h,'Number'),(4,b'*\0\0\0'));self.registry.close_session(s)
    def test_two_import_libraries(self):
        raw=Path('build/ws07a/fixture.exe').read_bytes()
        self.assertEqual({(d.lower(),s) for d,s,_,_ in Image(raw).import_slots},{(d,s) for d,ss in LIBRARIES.items() for s in ss})
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
    def test_typed_handles_and_sequence(self):
        s=Session(self.files,self.grants,self.registry,'Alice','App')
        try:
            a=f.PACKET.unpack(s.dispatch(f.packet(f.OPEN,1,3,1,b'C:\\Documents\\a')))[5]
            b=f.PACKET.unpack(s.dispatch(f.packet(r.CREATE,2,3,0,'key\0'.encode('utf-16-le'))))[5]
            self.assertNotEqual(a,b)
            self.assertEqual(f.PACKET.unpack(s.dispatch(f.packet(f.CLOSE_FILE,3,b)))[4],6)
            self.assertEqual(f.PACKET.unpack(s.dispatch(f.packet(r.CLOSE,4,a)))[4],6)
            self.assertEqual(f.PACKET.unpack(s.dispatch(f.packet(r.CLOSE,5,b)))[4],0)
            self.assertEqual(f.PACKET.unpack(s.dispatch(f.packet(f.CLOSE_FILE,6,a)))[4],0)
            s.dispatch(f.packet(f.DONE,7,42));self.assertTrue(s.done)
        finally:s.close()
    def test_leaks_and_bad_sequence(self):
        s=Session(self.files,self.grants,self.registry,'Alice','App')
        try:
            s.dispatch(f.packet(r.CREATE,1,3,0,'key\0'.encode('utf-16-le')))
            with self.assertRaises(ProtocolError):s.dispatch(f.packet(f.DONE,2,42))
            with self.assertRaises(ProtocolError):s.dispatch(f.packet(f.OPEN,3,3,1,b'C:\\Documents\\a'))
        finally:s.close()
        self.assertEqual(self.files.counts(),(0,0));self.assertEqual(self.registry.counts(),(0,0))
    def test_unknown_mode(self):
        with self.assertRaises(ValueError):run(self.files,self.grants,self.registry,mode='external.exe')
