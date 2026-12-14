"""Unified owned-PE process: file, registry, audio, and window services."""
import os,selectors,signal,subprocess,time
from pathlib import Path
from dataclasses import dataclass
from ws09a.broker import Session as Services
from runtime.session_handles import HandleKind
from ws06b import broker as wire
from ws07c import broker as gui
from wswindows import WM_LBUTTONDOWN
from wsbroker import ProtocolError
from wsaudio import wav_bytes
CHILD=Path(__file__).resolve().parents[1]/'build/ws09b/child'
class Session(Services):
    def __init__(self, files, grants, registry, sound, windows, user, app):
        self.snapshot = None
        super().__init__(files, grants, registry, sound, user, app)
        self.gui = self._lifetime.acquire(
            'windows', lambda: gui.Session(windows, timers=True),
            lambda session: session.close())

    def _check_completion(self):
        if self.handles.count(HandleKind.GUI) or self.gui.windows or self.gui.dcs:
            raise ProtocolError('GUI resource leak')
        super()._check_completion()

    def _route_request(self, request):
        op, seq = request.operation, request.sequence
        a, b, data = request.first, request.second, request.payload
        if not (gui.CREATE <= op <= gui.DESTROY or op in (gui.SET_TIMER, gui.KILL_TIMER)):
            return super()._route_request(request)
        if op not in (gui.CREATE,gui.PEEK):
            # 0 is an invalid GUI handle; retain framing validation in backend.
            a=self.handles.resolve(a, HandleKind.GUI)
        if op==gui.RELEASEDC:b=self.handles.resolve(b, HandleKind.GUI)
        before=set(self.gui.dcs)
        snapshot=None
        if op==gui.DESTROY and a and a%2==0 and a//2 in self.gui.windows:
            snapshot=self.gui.service.host_snapshot(a//2)
        response=self.gui.dispatch(wire.packet(op,self.gui.seq+1,a,b,data))
        _,_,_,_,status,value,payload=wire.PACKET.unpack(response)
        self.seq=seq
        if not status:
            if op in (gui.CREATE,gui.GETDC):value=self.handles.publish(HandleKind.GUI, value)
            elif op==gui.RELEASEDC:self.handles.remove_backend(HandleKind.GUI, b)
            elif op==gui.DESTROY:
                self.handles.remove_backend(HandleKind.GUI, a)
                for dc in before-set(self.gui.dcs):self.handles.remove_backend(HandleKind.GUI, dc)
                self.snapshot=snapshot
            elif op==gui.SHOW and b==5:
                self.gui.service.host_focus(a//2)
                self.gui.service.host_key(a//2,65,True)
                self.gui.service.host_mouse(a//2,1,2,WM_LBUTTONDOWN)
            elif op==gui.PEEK and value==1:
                parts=list(gui.MSG.unpack_from(payload))
                parts[0] = self.handles.public_for(HandleKind.GUI, parts[0])
                if not parts[0]:
                    raise ProtocolError('unknown message HWND')
                payload=gui.MSG.pack(*parts)
        return wire.packet(op,seq,status,value,payload)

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
    if mode not in ('normal','trap'):raise ValueError('fixed fixture mode')
    session=Session(files,grants,registry,sound,windows,user,app)
    try:
        with subprocess.Popen([str(CHILD),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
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
