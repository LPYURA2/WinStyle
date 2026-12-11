"""Trusted host-side PCM mixer and output contract.
Fixed 16-bit stereo output, no OS-specific device access here.
The caller supplies the output clock and selected stream capabilities.
"""
import struct
from dataclasses import dataclass
from threading import RLock
from wsaudio import AudioService, AudioError, PCM, check

MAX_BLOCK=4096
MAX_INPUTS=64
UNITY=32768
@dataclass(frozen=True)
class Input:
    handle:int
    gain:int=UNITY
    muted:bool=False
@dataclass(frozen=True)
class Block:
    format:PCM
    frames:int
    data:bytes
    underruns:tuple

class Mixer:
    def __init__(self,service,rate=44100):
        check(type(service) is AudioService,'audio service')
        self.service=service
        self.format=PCM(rate,2)
        self._lock=RLock()
        self._inputs={}
    def attach(self,h,gain=UNITY,muted=False):
        with self._lock,self.service._lock:
            check(type(h) is int and h in self.service._streams,'stream')
            check(h not in self._inputs and len(self._inputs)<MAX_INPUTS,'input budget')
            check(self.service._streams[h].format.rate==self.format.rate,'sample rate mismatch')
            check(type(gain) is int and 0<=gain<=UNITY and type(muted) is bool,'gain')
            self._inputs[h]=Input(h,gain,muted)
    def configure(self,h,*,gain,muted):
        with self._lock:
            check(type(h) is int and h in self._inputs,'input')
            check(type(gain) is int and 0<=gain<=UNITY and type(muted) is bool,'gain')
            self._inputs[h]=Input(h,gain,muted)
    def detach(self,h):
        with self._lock:
            check(type(h) is int and h in self._inputs,'input')
            del self._inputs[h]
    def render(self,frames):
        check(type(frames) is int and 1<=frames<=MAX_BLOCK,'block frames')
        with self._lock,self.service._lock:
            sums=[0]*(frames*2)
            underruns=[]
            for h,i in list(self._inputs.items()):
                if h not in self.service._streams:
                    del self._inputs[h];continue
                fmt,data=self.service.host_take(h,frames)
                n=len(data)//fmt.frame
                if n<frames:underruns.append(h)
                if i.muted or i.gain==0:continue
                for j,s in enumerate(struct.iter_unpack('<h',data)):
                    sample=s[0]*i.gain
                    if fmt.channels==1:
                        sums[2*j]+=sample;sums[2*j+1]+=sample
                    else:sums[j]+=sample
            # Accumulate before clipping so result does not depend on input order.
            samples=[max(-32768,min(32767, v//UNITY if v>=0 else -((-v)//UNITY))) for v in sums]
            return Block(self.format,frames,struct.pack('<'+'h'*len(samples),*samples),tuple(underruns))
    def counts(self):
        with self._lock:return len(self._inputs)

class MemorySink:
    """Bounded test sink, not a physical audio device. Explicit backpressure."""
    def __init__(self,fmt,capacity_frames=16384):
        check(type(fmt) is PCM and fmt.channels==2,'sink format')
        check(type(capacity_frames) is int and 1<=capacity_frames<=65536,'sink capacity')
        self.format=fmt;self.capacity=capacity_frames*fmt.frame
        self._data=bytearray();self._lock=RLock()
    def submit(self,block):
        with self._lock:
            check(type(block) is Block and block.format==self.format,'sink format')
            check(type(block.frames) is int and 1<=block.frames<=MAX_BLOCK and type(block.data) is bytes and len(block.data)==block.frames*self.format.frame,'block')
            if len(self._data)+len(block.data)>self.capacity:return False
            self._data.extend(block.data);return True
    def read(self,frames):
        check(type(frames) is int and 0<=frames<=65536,'sink read')
        with self._lock:
            n=min(len(self._data),frames*self.format.frame)
            result=bytes(self._data[:n]);del self._data[:n];return result
