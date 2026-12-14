"""Unified owned-PE process: file, registry, audio, and window services."""
import os,selectors,signal,subprocess,time
from pathlib import Path
from dataclasses import dataclass
from ws09b.broker import Session as Services
from runtime import wire
from ws07c import broker as gui
from wswindows import WM_LBUTTONDOWN
from wsbroker import ProtocolError
from wsaudio import wav_bytes
CHILD=Path(__file__).resolve().parents[1]/'build/ws09c/child'
GET_PID = wire.Operation.GET_PID.value
class Session(Services):
    pid=None
    def _route_request(self, request):
        if request.operation != GET_PID:
            return super()._route_request(request)
        if (request.first or request.second or any(request.payload)
                or type(self.pid) is not int or not 0 < self.pid <= 0xffffffff):
            raise ProtocolError('process context')
        self.seq = request.sequence
        return wire.packet(GET_PID, request.sequence, 0, self.pid)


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
