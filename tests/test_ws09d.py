import tempfile,unittest,io,wave,struct,subprocess
from pathlib import Path
from wsfiles import FileBroker,Grant
from wsregistry import Registry
from wsaudio import AudioService
from wswindows import WindowService
from wsbroker import ProtocolError
from ws09d.broker import Session,run,GET_PID,CHILD,EVENT_CREATE,EVENT_SET,EVENT_WAIT,EVENT_CLOSE
from ws09d.embed import prepare,APIS,LIBRARIES
from ws06b import broker as f
from ws07c import broker as g
from pecheck import Image
class Clock:
    def __init__(self):self.now=0
    def __call__(self):self.now+=20_000_000;return self.now
class RuntimeEvents(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        root=Path(t.name);self.docs=root/'Documents';self.docs.mkdir()
        projects=root/'Projects';projects.mkdir();runtime=root/'Runtime';runtime.mkdir()
        (projects/'native.txt').write_bytes(b'native file')
        (runtime/'engine.dll').write_bytes(b'engine')
        self.grants=[Grant('C',('Documents',),str(self.docs),3),Grant('D',('Projects',),str(projects),3),Grant('C',('WinStyle','Runtime'),str(runtime),1)]
        self.files=FileBroker();self.registry=Registry(root/'registry.db');self.addCleanup(self.registry.shutdown)
        self.sound=AudioService();self.windows=WindowService(clock=Clock())
    def run_fixture(self,mode='normal'):
        return run(self.files,self.grants,self.registry,self.sound,self.windows,mode=mode)
    def test_real_pe_four_services(self):
        result=self.run_fixture()
        self.assertEqual((result.file_remaining,result.registry_remaining,result.audio_remaining,result.window_remaining),((0,0),(0,0),(0,0,0),(0,0,0)))
        self.assertEqual(self.windows.timer_count(),0)
        self.assertEqual(result.event_remaining,(0,0))
        self.assertEqual((self.docs/'project.txt').read_bytes(),b'WinStyle project')
        with wave.open(io.BytesIO(result.wav),'rb') as w:
            self.assertEqual(w.readframes(32),struct.pack('<32h',*(i*97-1500 for i in range(32)))*2)
        width,height,pixels=result.snapshot
        self.assertEqual((width,height),(8,6))
        self.assertEqual(pixels[(3*width+2)*4:(3*width+2)*4+4],bytes((0,85,170,255)))
        s=self.registry.session('Alice','App');h=self.registry.open(s,r'Software\Settings')
        self.assertEqual(self.registry.query(s,h,'Number'),(4,b'*\0\0\0'));self.registry.close_session(s)
    def test_crash_cleanup_all(self):
        with self.assertRaises(ProtocolError):self.run_fixture('trap')
        self.assertEqual(self.files.counts(),(0,0));self.assertEqual(self.registry.counts(),(0,0))
        self.assertEqual(self.sound.counts(),(0,0,0));self.assertEqual(self.windows.counts(),(0,0,0))
        self.assertEqual(self.windows.timer_count(),0)
    def test_imports(self):
        raw=Path('build/ws09d/fixture.exe').read_bytes()
        self.assertEqual({(d.lower(),s) for d,s,_,_ in Image(raw).import_slots},{(d,s) for d,ss in LIBRARIES.items() for s in ss})
        self.assertEqual(set(prepare(raw)[4]),set(APIS));self.assertEqual(len(LIBRARIES),5)
    def test_typed_gui_handles(self):
        s=Session(self.files,self.grants,self.registry,self.sound,self.windows,'Alice','App')
        try:
            def call(op,a=0,b=0,data=b''):
                return f.PACKET.unpack(s.dispatch(f.packet(op,s.seq+1,a,b,data)))
            h=call(f.OPEN,3,1,b'C:\\Documents\\a')[5]
            w=call(g.CREATE,8,6,'window\0'.encode('utf-16-le'))[5]
            dc=call(g.GETDC,w)[5]
            self.assertEqual(len({h,w,dc}),3)
            self.assertEqual(call(f.CLOSE_FILE,w)[4],6)
            self.assertEqual(call(g.DESTROY,h)[4],6)
            self.assertEqual(call(g.RELEASEDC,w,h)[4],6)
            with self.assertRaises(ProtocolError):call(f.DONE,42)
            self.assertEqual(call(g.DESTROY,w)[4],0)
            self.assertEqual(call(g.PIXEL,dc,0,b'\0'*8)[4],6)
            self.assertEqual(call(f.CLOSE_FILE,h)[4],0)
            call(f.DONE,42);self.assertTrue(s.done)
        finally:s.close()
    def test_window_init_rollback(self):
        self.windows.session=lambda: (_ for _ in ()).throw(RuntimeError('unavailable'))
        with self.assertRaises(RuntimeError):Session(self.files,self.grants,self.registry,self.sound,self.windows,'Alice','App')
        self.assertEqual(self.files.counts(),(0,0));self.assertEqual(self.registry.counts(),(0,0));self.assertEqual(self.sound.counts(),(0,0,0))
    def test_gui_done_rejected(self):
        s=Session(self.files,self.grants,self.registry,self.sound,self.windows,'Alice','App')
        try:
            with self.assertRaises(ProtocolError):s.dispatch(f.packet(g.DONE,1,42))
            self.assertEqual(s.seq,0)
        finally:s.close()
    def test_readonly_and_released_faults(self):
        for mode in ('readonly','released'):
            # Separate roots because the fixture opens project.txt exclusively.
            with self.subTest(mode=mode):
                with self.assertRaises(ProtocolError):self.run_fixture(mode)
                self.assertEqual(self.files.counts(),(0,0));self.assertEqual(self.registry.counts(),(0,0))
                self.assertEqual(self.sound.counts(),(0,0,0));self.assertEqual(self.windows.counts(),(0,0,0))
                (self.docs/'project.txt').unlink()
    def test_memory_policy(self):
        self.assertEqual(subprocess.run([str(CHILD),'policy'],timeout=5).returncode,0)
    def test_pid_framing(self):
        s=Session(self.files,self.grants,self.registry,self.sound,self.windows,'Alice','App')
        try:
            with self.assertRaises(ProtocolError):s.dispatch(f.packet(GET_PID,1))
            s.pid=12345
            with self.assertRaises(ProtocolError):s.dispatch(f.packet(GET_PID,1,1))
            self.assertEqual(f.PACKET.unpack(s.dispatch(f.packet(GET_PID,1)))[5],12345)
        finally:s.close()

    def test_event_type_and_cleanup(self):
        s=Session(self.files,self.grants,self.registry,self.sound,self.windows,'Alice','App')
        try:
            def call(op,a=0):return f.PACKET.unpack(s.dispatch(f.packet(op,s.seq+1,a)))
            h=call(EVENT_CREATE)[5]
            self.assertEqual(call(EVENT_WAIT,h)[5],258)
            self.assertEqual(call(EVENT_SET,h)[4],0)
            self.assertEqual(call(EVENT_WAIT,h)[5],0)
            self.assertEqual(call(f.CLOSE_FILE,h)[4],6)
            with self.assertRaises(ProtocolError):call(f.DONE,42)
            self.assertEqual(call(EVENT_CLOSE,h)[4],0)
            self.assertEqual(call(EVENT_SET,h)[4],6)
        finally:s.close()
        self.assertEqual(s.events.counts(),(0,0))
    def test_event_bad_frame(self):
        s=Session(self.files,self.grants,self.registry,self.sound,self.windows,'Alice','App')
        try:
            for q in (f.packet(EVENT_CREATE,2),f.packet(EVENT_CREATE,1,2),f.packet(EVENT_CREATE,1,0,1)):
                with self.assertRaises(ProtocolError):s.dispatch(q)
            self.assertEqual(s.seq,0)
        finally:s.close()

    def test_combined_request_budget(self):
        from ws09c.broker import Session as PreviousSession
        self.assertEqual(PreviousSession.request_limit,64)
        s=Session(self.files,self.grants,self.registry,self.sound,self.windows,'Alice','App')
        try:
            self.assertEqual(s.request_limit,128)
            h=f.PACKET.unpack(s.dispatch(f.packet(EVENT_CREATE,1)))[5]
            for sequence in range(2,128):
                response=s.dispatch(f.packet(EVENT_WAIT,sequence,h))
                self.assertEqual(f.PACKET.unpack(response)[5],258)
            s.dispatch(f.packet(EVENT_CLOSE,128,h))
            with self.assertRaises(ProtocolError):s.dispatch(f.packet(f.DONE,129,42))
            self.assertEqual(s.seq,128)
        finally:s.close()
        self.assertEqual(s.events.counts(),(0,0))
