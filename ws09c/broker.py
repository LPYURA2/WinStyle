"""Unified owned-PE process: file, registry, audio, and window services."""
import os,selectors,signal,subprocess,time
from pathlib import Path
from dataclasses import dataclass
from ws09b.broker import Session as Services
from ws06b import broker as wire
from ws07c import broker as gui
from wswindows import WM_LBUTTONDOWN
from wsbroker import ProtocolError
from wsaudio import wav_bytes
CHILD=Path(__file__).resolve().parents[1]/'build/ws09c/child'
GET_PID=70
class Session(Services):
    pid=None
    def dispatch(self,raw):
        if type(raw) is bytes and len(raw)==wire.PACKET.size:
            m,v,op,seq,a,b,data=wire.PACKET.unpack(raw)
            if op==GET_PID:
                if self.closed or self.done or self.seq>=self.request_limit or (m,v,seq)!=(wire.MAGIC,wire.VERSION,self.seq+1) or a or b or any(data) or type(self.pid) is not int or not 0<self.pid<=0xffffffff:
                    raise ProtocolError('process context')
                self.seq=seq;return wire.packet(op,seq,0,self.pid)
        return super().dispatch(raw)

@dataclass(frozen=True)
class Result:
    requests:int
    file_remaining:tuple
    registry_remaining:tuple
    audio_remaining:tuple
    window_remaining:tuple
    wav:bytes
    snapshot:tuple
def run(files,grants,registry,sound,windows,user='Alice',app='App',mode='normal'):
    if mode not in ('normal','trap','readonly','released'):raise ValueError('fixed fixture mode')
    session=Session(files,grants,registry,sound,windows,user,app)
    try:
        with subprocess.Popen([str(CHILD),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
            session.pid=child.pid
            deadline=time.monotonic()+wire.TIMEOUT
            try:
                infd=child.stdin.fileno();outfd=child.stdout.fileno()
                os.set_blocking(infd,False);os.set_blocking(outfd,False)
                while not session.done:wire.write_packet(infd,session.dispatch(wire.read_packet(outfd,deadline)),deadline)
                child.stdin.close()
                if child.wait(timeout=max(0,deadline-time.monotonic())):raise ProtocolError('child failed')
                wire.io_ready(outfd,selectors.EVENT_READ,deadline)
                if os.read(outfd,1):raise ProtocolError('extra output')
            except subprocess.TimeoutExpired as exc:raise ProtocolError('deadline') from exc
            finally:
                if child.poll() is None:
                    try:os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    child.wait()
    finally:session.close()
    if session.audio.format is None or session.snapshot is None:raise ProtocolError('missing output')
    return Result(session.seq,files.counts(),registry.counts(),sound.counts(),windows.counts(),wav_bytes(session.audio.format,bytes(session.audio.capture)),session.snapshot)
