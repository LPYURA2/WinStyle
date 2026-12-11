import struct,unittest
from wsaudio import AudioService,AudioError,PCM
from wsmixer import Mixer,MemorySink,Block,UNITY,MAX_BLOCK
def pcm(*samples):return struct.pack('<'+'h'*len(samples),*samples)
class HostMixer(unittest.TestCase):
    def setUp(self):
        self.a=AudioService();self.s=self.a.session();self.m=Mixer(self.a)
        self.addCleanup(self.a.close_session,self.s)
    def stream(self,channels=2):
        return self.a.open(self.s,PCM(44100,channels))
    def test_mix_and_clip(self):
        a,b=self.stream(),self.stream()
        self.m.attach(a);self.m.attach(b)
        self.a.write(self.s,a,pcm(30000,-30000,100,200))
        self.a.write(self.s,b,pcm(10000,-10000,-50,20))
        self.assertEqual(self.m.render(2).data,pcm(32767,-32768,50,220))
    def test_mono_gain(self):
        a=self.stream(1);self.m.attach(a,gain=UNITY//2)
        self.a.write(self.s,a,pcm(101,-101))
        self.assertEqual(self.m.render(2).data,pcm(50,50,-50,-50))
    def test_silence_underrun(self):
        a=self.stream();self.m.attach(a);self.a.write(self.s,a,pcm(1,2))
        b=self.m.render(2)
        self.assertEqual(b.data,pcm(1,2,0,0));self.assertEqual(b.underruns,(a,))
        self.assertEqual(self.a.counts()[2],0)
    def test_muted_stream_consumed(self):
        a=self.stream();self.m.attach(a,muted=True)
        self.a.write(self.s,a,pcm(1,2))
        self.assertEqual(self.m.render(1).data,pcm(0,0))
        self.assertEqual(self.a.counts()[2],0)
        self.m.configure(a,gain=UNITY,muted=False);self.a.write(self.s,a,pcm(3,4))
        self.assertEqual(self.m.render(1).data,pcm(3,4))
    def test_closed_stream_removed(self):
        a=self.stream();self.m.attach(a);self.a.close(self.s,a)
        self.assertEqual(self.m.render(1).data,pcm(0,0));self.assertEqual(self.m.counts(),0)
    def test_detach_keeps_pending(self):
        a=self.stream();self.m.attach(a);self.a.write(self.s,a,pcm(1,2))
        self.m.detach(a);self.assertEqual(self.m.render(1).data,pcm(0,0))
        self.assertEqual(self.a.counts()[2],4)
    def test_mismatch_and_invalid(self):
        a=self.a.open(self.s,PCM(48000,2))
        with self.assertRaises(AudioError):self.m.attach(a)
        b=self.stream()
        with self.assertRaises(AudioError):self.m.attach(b,gain=-1)
        with self.assertRaises(AudioError):self.m.render(MAX_BLOCK+1)
        self.assertEqual(self.m.counts(),0)
    def test_order_independent_clipping(self):
        hs=[self.stream() for _ in range(3)]
        for h in hs:self.m.attach(h)
        for h,x in zip(hs,[30000,30000,-30000]):self.a.write(self.s,h,pcm(x,x))
        self.assertEqual(self.m.render(1).data,pcm(30000,30000))
    def test_sink_backpressure(self):
        sink=MemorySink(PCM(44100,2),2)
        a=self.stream();self.m.attach(a)
        self.a.write(self.s,a,pcm(1,2,3,4,5,6))
        first=self.m.render(2);second=self.m.render(1)
        self.assertTrue(sink.submit(first));self.assertFalse(sink.submit(second))
        self.assertEqual(sink.read(1),pcm(1,2))
        self.assertTrue(sink.submit(second));self.assertEqual(sink.read(2),pcm(3,4,5,6))
    def test_sink_rejects_bad_block(self):
        sink=MemorySink(PCM(44100,2))
        with self.assertRaises(AudioError):sink.submit(Block(PCM(44100,2),2,b'x',()))
        with self.assertRaises(AudioError):sink.submit(Block(PCM(48000,2),1,b'\0'*4,()))
        self.assertEqual(sink.read(1),b'')
