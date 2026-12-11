import tempfile,unittest,io,wave,struct
from pathlib import Path
from wsfiles import FileBroker,Grant
from wsregistry import Registry
from wsaudio import AudioService
from wsbroker import ProtocolError
from ws09a.broker import Session,run
from ws09a.embed import prepare,APIS,LIBRARIES
from ws06b import broker as f
from ws06d import broker as r
from ws08a import broker as a
from pecheck import Image
class UnifiedRuntime(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        root=Path(t.name);self.docs=root/'Documents';self.docs.mkdir()
        self.projects=root/'Projects';self.projects.mkdir()
        runtime=root/'Runtime';runtime.mkdir()
        (self.projects/'native.txt').write_bytes(b'native file')
        (runtime/'engine.dll').write_bytes(b'engine')
        self.grants=[Grant('C',('Documents',),str(self.docs),3),Grant('D',('Projects',),str(self.projects),3),Grant('C',('WinStyle','Runtime'),str(runtime),1)]
        self.files=FileBroker();self.registry=Registry(root/'registry.db');self.addCleanup(self.registry.shutdown);self.sound=AudioService()
    def run_fixture(self,mode='normal'):
        return run(self.files,self.grants,self.registry,self.sound,mode=mode)
    def test_real_pe_three_services(self):
        result=self.run_fixture()
        self.assertEqual((result.file_remaining,result.registry_remaining,result.audio_remaining),((0,0),(0,0),(0,0,0)))
        self.assertEqual((self.docs/'project.txt').read_bytes(),b'WinStyle project')
        with wave.open(io.BytesIO(result.wav),'rb') as w:
            self.assertEqual((w.getframerate(),w.getnchannels(),w.getnframes()),(44100,2,32))
            self.assertEqual(w.readframes(32),struct.pack('<32h',*(i*97-1500 for i in range(32)))*2)
        s=self.registry.session('Alice','App');h=self.registry.open(s,r'Software\Settings')
        self.assertEqual(self.registry.query(s,h,'Number'),(4,b'*\0\0\0'));self.registry.close_session(s)
    def test_crash_cleanup_all(self):
        with self.assertRaises(ProtocolError):self.run_fixture('trap')
        self.assertEqual(self.files.counts(),(0,0));self.assertEqual(self.registry.counts(),(0,0));self.assertEqual(self.sound.counts(),(0,0,0))
    def test_imports(self):
        raw=Path('build/ws09a/fixture.exe').read_bytes()
        self.assertEqual({(d.lower(),s) for d,s,_,_ in Image(raw).import_slots},{(d,s) for d,ss in LIBRARIES.items() for s in ss})
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
    def test_typed_handles(self):
        s=Session(self.files,self.grants,self.registry,self.sound,'Alice','App')
        try:
            def call(op,x=0,y=0,data=b''):
                return f.PACKET.unpack(s.dispatch(f.packet(op,s.seq+1,x,y,data)))
            h=call(f.OPEN,3,1,b'C:\\Documents\\a')[5]
            k=call(r.CREATE,3,0,'key\0'.encode('utf-16-le'))[5]
            v=call(a.OPEN,44100,2)[5]
            self.assertEqual(len({h,k,v}),3)
            self.assertEqual(call(f.CLOSE_FILE,v)[4],6)
            self.assertEqual(call(r.CLOSE,v)[4],6)
            self.assertEqual(call(a.CLOSE,k)[4],5)
            self.assertEqual(call(a.WRITE,v,4,b'abcd')[4],0)
            with self.assertRaises(ProtocolError):call(f.DONE,42)
            self.assertEqual(call(a.CLOSE,v)[4],0)
            self.assertEqual(call(r.CLOSE,k)[4],0)
            self.assertEqual(call(f.CLOSE_FILE,h)[4],0)
            call(f.DONE,42);self.assertTrue(s.done)
        finally:s.close()
    def test_bad_sequence_and_opcode(self):
        s=Session(self.files,self.grants,self.registry,self.sound,'Alice','App')
        try:
            for raw in (f.packet(a.OPEN,2,44100,2),f.packet(a.DONE,1,42),f.packet(a.OPEN,1,44100,2,b'x')):
                with self.assertRaises(ProtocolError):s.dispatch(raw)
            self.assertEqual(s.seq,0)
        finally:s.close()
    def test_init_failure_cleanup(self):
        self.sound.session=lambda: (_ for _ in ()).throw(RuntimeError('unavailable'))
        with self.assertRaises(RuntimeError):Session(self.files,self.grants,self.registry,self.sound,'Alice','App')
        self.assertEqual(self.files.counts(),(0,0));self.assertEqual(self.registry.counts(),(0,0))
