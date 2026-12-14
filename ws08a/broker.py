"""Fixed PCM fixture and synchronous trusted WAV capture sink."""
import os,signal,subprocess,time
from pathlib import Path
from dataclasses import dataclass
from runtime.wire import packet,PACKET,MAGIC,VERSION,CAP,MAX_REQUESTS,TIMEOUT,read_packet,write_packet,io_ready,Operation
import selectors
from wsbroker import ProtocolError
from wsaudio import AudioService,AudioError,PCM,wav_bytes
CHILD=Path(__file__).resolve().parents[1]/'build/ws08a/child'
OPEN = Operation.AUDIO_OPEN.value
WRITE = Operation.AUDIO_WRITE.value
RESET = Operation.AUDIO_RESET.value
CLOSE = Operation.AUDIO_CLOSE.value
DONE = Operation.AUDIO_COMPLETE.value
class Session:
    def __init__(self,table):
        self.table=table;self.sid=table.session();self.h=None;self.seq=0;self.closed=False;self.done=False;self.format=None;self.capture=bytearray()
    def close(self):
        if not self.closed:self.table.close_session(self.sid);self.h=None;self.closed=True
    def dispatch(self,raw):
        if self.closed or self.done or self.seq>=MAX_REQUESTS or type(raw) is not bytes or len(raw)!=PACKET.size:raise ProtocolError('state or size')
        m,v,op,seq,a,b,data=PACKET.unpack(raw)
        if (m,v,seq)!=(MAGIC,VERSION,self.seq+1) or not OPEN<=op<=DONE:raise ProtocolError('header')
        if op==WRITE:
            if not 0<b<=CAP or any(data[b:]):raise ProtocolError('PCM payload')
        elif any(data) or (op!=OPEN and b):raise ProtocolError('reserved')
        if op==DONE and (a!=42 or self.h is not None):raise ProtocolError('result or leaked stream')
        self.seq=seq
        try:
            if op==OPEN:
                if self.h is not None or self.format is not None:return packet(op,seq,4)
                fmt=PCM(a,b);self.h=self.table.open(self.sid,fmt);self.format=fmt
                return packet(op,seq,0,self.h)
            if op==DONE:self.done=True;return packet(op,seq,0,1)
            if self.h is None or a!=self.h:return packet(op,seq,5)
            if op==WRITE:
                self.table.write(self.sid,a,data[:b])
                fmt,block=self.table.host_take(a,b//self.format.frame)
                if fmt!=self.format or len(block)!=b:raise ProtocolError('capture mismatch')
                self.capture.extend(block);return packet(op,seq,0,b)
            if op==RESET:self.table.reset(self.sid,a)
            else:self.table.close(self.sid,a);self.h=None
            return packet(op,seq)
        except AudioError:return packet(op,seq,32 if op==OPEN else 11)
@dataclass(frozen=True)
class Result:
    requests:int
    remaining:tuple
    wav:bytes
def run(table=None,mode='normal'):
    if mode not in ('normal','trap'):raise ValueError('fixed fixture mode')
    if table is None:table=AudioService()
    s=Session(table)
    try:
        with subprocess.Popen([str(CHILD),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
            deadline=time.monotonic()+TIMEOUT
            try:
                infd=child.stdin.fileno();outfd=child.stdout.fileno()
                os.set_blocking(infd,False);os.set_blocking(outfd,False)
                while not s.done:write_packet(infd,s.dispatch(read_packet(outfd,deadline)),deadline)
                child.stdin.close()
                if child.wait(timeout=max(0,deadline-time.monotonic())):raise ProtocolError('child failed')
                io_ready(outfd,selectors.EVENT_READ,deadline)
                if os.read(outfd,1):raise ProtocolError('extra output')
            except subprocess.TimeoutExpired as exc:raise ProtocolError('deadline') from exc
            finally:
                if child.poll() is None:
                    try:os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    child.wait()
    finally:s.close()
    if s.format is None:raise ProtocolError('no audio')
    return Result(s.seq,table.counts(),wav_bytes(s.format,bytes(s.capture)))
