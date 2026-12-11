import io,struct,unittest,wave
from pathlib import Path
from wsaudio import AudioService,AudioError,PCM,MAX_QUEUED
from ws08a.broker import run,Session,packet,PACKET,OPEN,WRITE,CLOSE,DONE
from ws08a.embed import prepare,APIS
from wsbroker import ProtocolError
from pecheck import Image
class Audio(unittest.TestCase):
    def setUp(self):self.a=AudioService()
    def test_real_pe_wav(self):
        r=run(self.a);self.assertEqual(r.remaining,(0,0,0))
        with wave.open(io.BytesIO(r.wav),'rb') as w:
            self.assertEqual((w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes()),(44100,2,2,32))
            self.assertEqual(w.readframes(32),struct.pack('<32h',*(i*97-1500 for i in range(32)))*2)
    def test_crash_cleanup(self):
        with self.assertRaises(ProtocolError):run(self.a,'trap')
        self.assertEqual(self.a.counts(),(0,0,0))
    def test_imports(self):
        raw=Path('build/ws08a/fixture.exe').read_bytes()
        self.assertEqual({(d.lower(),s) for d,s,_,_ in Image(raw).import_slots},{('winmm.dll',s) for s in APIS})
        self.assertEqual(set(prepare(raw)[-1]),set(APIS))
    def test_queue_order(self):
        s=self.a.session();h=self.a.open(s,PCM(48000,2))
        self.a.write(s,h,b'abcd');self.a.write(s,h,b'efghijkl')
        self.assertEqual(self.a.host_take(h,2),(PCM(48000,2),b'abcdefgh'))
        self.assertEqual(self.a.host_take(h,2)[1],b'ijkl')
        self.a.close(s,h);self.a.close_session(s);self.assertEqual(self.a.counts(),(0,0,0))
    def test_owner_and_reset(self):
        s=self.a.session();other=self.a.session();h=self.a.open(s,PCM(22050,1))
        self.a.write(s,h,b'ab')
        with self.assertRaises(AudioError):self.a.reset(other,h)
        with self.assertRaises(AudioError):self.a.close(s,h)
        self.a.reset(s,h);self.a.close(s,h);self.a.close_session(s);self.a.close_session(other)
        self.assertEqual(self.a.counts(),(0,0,0))
    def test_invalid_format(self):
        for r,c in [(0,2),(44100,3),(44100,True),(False,1)]:
            with self.assertRaises(AudioError):PCM(r,c)
    def test_queue_budget(self):
        s=self.a.session();h=self.a.open(s,PCM(44100,2))
        self.a.write(s,h,b'\0'*MAX_QUEUED)
        with self.assertRaises(AudioError):self.a.write(s,h,b'\0'*4)
        self.assertEqual(self.a.counts()[2],MAX_QUEUED)
        self.a.close_session(s);self.assertEqual(self.a.counts(),(0,0,0))
    def test_alignment(self):
        s=self.a.session();h=self.a.open(s,PCM(44100,2))
        with self.assertRaises(AudioError):self.a.write(s,h,b'abc')
        self.assertEqual(self.a.counts()[2],0);self.a.close_session(s)
    def test_ipc_frames(self):
        s=Session(self.a)
        try:
            for q in (packet(OPEN,2,44100,2),packet(OPEN,1,44100,2,b'x'),packet(WRITE,1,1,257),packet(WRITE,1,1,1,b'xy')):
                with self.assertRaises(ProtocolError):s.dispatch(q)
            self.assertEqual(s.seq,0)
            h=PACKET.unpack(s.dispatch(packet(OPEN,1,44100,2)))[5]
            self.assertEqual(PACKET.unpack(s.dispatch(packet(WRITE,2,h+1,4,b'abcd')))[4],5)
            with self.assertRaises(ProtocolError):s.dispatch(packet(DONE,3,42))
            s.dispatch(packet(CLOSE,3,h));s.dispatch(packet(DONE,4,42));self.assertTrue(s.done)
        finally:s.close()
    def test_unknown_mode(self):
        with self.assertRaises(ValueError):run(self.a,'external.exe')
