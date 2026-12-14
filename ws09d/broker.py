"""Unified owned-PE process: file, registry, audio, and window services."""
import os,selectors,signal,subprocess,time
from pathlib import Path
from dataclasses import dataclass
from ws09c.broker import Session as Services
from wsresources import ResourceTable,ResourceError
from ws06b import broker as wire
from ws07c import broker as gui
from wswindows import WM_LBUTTONDOWN
from wsbroker import ProtocolError
from wsaudio import wav_bytes
CHILD=Path(__file__).resolve().parents[1]/'build/ws09d/child'
GET_PID=70
EVENT_CREATE,EVENT_SET,EVENT_RESET,EVENT_WAIT,EVENT_CLOSE=range(71,76)
EVENT_TAG=1<<63
class Session(Services):
    request_limit = 128
    def __init__(self, *args):
        self.event_handles = set()
        super().__init__(*args)
        try:
            self.events = ResourceTable()
            self.event_sid = self._lifetime.acquire(
                'events', self.events.open_session, self.events.close_session)
        except BaseException:
            self.close()
            raise

    def close(self):
        try:
            super().close()
        finally:
            self.event_handles.clear()

    def dispatch(self,raw):
        if type(raw) is bytes and len(raw)==wire.PACKET.size:
            m,v,op,seq,a,b,data=wire.PACKET.unpack(raw)
            if op==wire.DONE and self.event_handles:raise ProtocolError('event leak')
            if EVENT_CREATE<=op<=EVENT_CLOSE:
                if self.closed or self.done or self.seq>=self.request_limit or (m,v,seq)!=(wire.MAGIC,wire.VERSION,self.seq+1) or b or any(data) or (op==EVENT_CREATE and a not in (0,1)):
                    raise ProtocolError('event frame')
                self.seq=seq
                try:
                    if op==EVENT_CREATE:
                        h=self.events.create_event(self.event_sid,signaled=bool(a))
                        if not 0<h<EVENT_TAG:raise ProtocolError('event handle range')
                        value=EVENT_TAG|h;self.event_handles.add(value)
                    else:
                        if a not in self.event_handles:return wire.packet(op,seq,6)
                        h=a^EVENT_TAG
                        if op==EVENT_SET:self.events.set(self.event_sid,h,True);value=1
                        elif op==EVENT_RESET:self.events.set(self.event_sid,h,False);value=1
                        elif op==EVENT_WAIT:value=0 if self.events.query(self.event_sid,h) else 258
                        else:self.events.close(self.event_sid,h);self.event_handles.remove(a);value=1
                    return wire.packet(op,seq,0,value)
                except ResourceError:return wire.packet(op,seq,6)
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
    event_remaining:tuple
def run(files,grants,registry,sound,windows,user='Alice',app='App',mode='normal'):
    return _run_owned_profile(CHILD, ('normal','trap','readonly','released'), files,grants,registry,sound,windows,user,app,mode)

def _run_owned_profile(child_path, allowed_modes, files,grants,registry,sound,windows,user,app,mode):
    """Internal supervisor for repository-built fixtures, not a public EXE launcher."""
    if mode not in allowed_modes:
        raise ValueError('fixed fixture mode')
    session=Session(files,grants,registry,sound,windows,user,app)
    try:
        with subprocess.Popen([str(child_path),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
            session.pid=child.pid
            deadline=time.monotonic()+wire.TIMEOUT
            try:
                infd=child.stdin.fileno();outfd=child.stdout.fileno()
                os.set_blocking(infd,False);os.set_blocking(outfd,False)
                while not session.done:
                    try:
                        request = wire.read_packet(outfd, deadline)
                    except ProtocolError as exc:
                        if str(exc) != 'truncated packet':
                            raise
                        status = child.wait(timeout=max(0, deadline-time.monotonic()))
                        raise ProtocolError(f'{exc}; requests={session.seq}, child_status={status}') from exc
                    wire.write_packet(infd, session.dispatch(request), deadline)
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
    return Result(session.seq,files.counts(),registry.counts(),sound.counts(),windows.counts(),wav_bytes(session.audio.format,bytes(session.audio.capture)),session.snapshot,session.events.counts())
