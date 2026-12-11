"""Host PCM queue, trusted capture/output boundary. No sound device access."""
from dataclasses import dataclass,field
from threading import RLock
import wave
import io
MAX_QUEUED=65536
MAX_STREAMS=64
class AudioError(ValueError):pass
def check(ok,msg):
    if not ok:raise AudioError(msg)
@dataclass(frozen=True)
class PCM:
    rate:int
    channels:int
    def __post_init__(self):
        check(type(self.rate) is int and self.rate in (22050,44100,48000) and type(self.channels) is int and self.channels in (1,2),'PCM format')
    @property
    def frame(self):return self.channels*2
@dataclass
class Stream:
    owner:int
    format:PCM
    pending:bytearray=field(default_factory=bytearray)
class AudioService:
    def __init__(self):
        self._lock=RLock();self._next=1;self._sessions=set();self._streams={};self._queued=0
    def _id(self):
        check(self._next<=0xffffffffffffffff,'id exhaustion')
        i=self._next;self._next+=1;return i
    def session(self):
        with self._lock:
            check(len(self._sessions)<64,'session limit')
            s=self._id();self._sessions.add(s);return s
    def _session(self,s):
        check(type(s) is int and s in self._sessions,'session')
    def _stream(self,s,h):
        self._session(s);check(type(h) is int and h in self._streams and self._streams[h].owner==s,'stream ownership')
        return self._streams[h]
    def open(self,s,fmt):
        with self._lock:
            self._session(s);check(type(fmt) is PCM and len(self._streams)<MAX_STREAMS,'stream format or budget')
            h=self._id();self._streams[h]=Stream(s,fmt);return h
    def write(self,s,h,data):
        with self._lock:
            v=self._stream(s,h)
            check(type(data) is bytes and 0<len(data)<=MAX_QUEUED and len(data)%v.format.frame==0,'PCM alignment')
            check(self._queued+len(data)<=MAX_QUEUED,'queue budget')
            v.pending.extend(data);self._queued+=len(data)
    def host_take(self,h,frames):
        """Trusted output sink only, not a guest operation."""
        with self._lock:
            check(type(h) is int and h in self._streams,'stream')
            check(type(frames) is int and 0<=frames<=MAX_QUEUED//2,'frame count')
            v=self._streams[h];n=min(len(v.pending),frames*v.format.frame)
            data=bytes(v.pending[:n]);del v.pending[:n];self._queued-=n
            return v.format,data
    def reset(self,s,h):
        with self._lock:
            v=self._stream(s,h);self._queued-=len(v.pending);v.pending.clear()
    def close(self,s,h):
        with self._lock:
            v=self._stream(s,h);check(not v.pending,'still playing');del self._streams[h]
    def close_session(self,s):
        with self._lock:
            self._session(s)
            for h in [h for h,v in self._streams.items() if v.owner==s]:
                self.reset(s,h);self.close(s,h)
            self._sessions.remove(s)
    def counts(self):
        with self._lock:return len(self._sessions),len(self._streams),self._queued
def wav_bytes(fmt,data):
    check(type(fmt) is PCM and type(data) is bytes and len(data)%fmt.frame==0,'capture')
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setnchannels(fmt.channels);w.setsampwidth(2);w.setframerate(fmt.rate);w.writeframes(data)
    return out.getvalue()
