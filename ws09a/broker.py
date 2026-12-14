"""Fixed combined file and registry service; one transport, separate typed handles."""
import os,selectors,signal,subprocess,time
from pathlib import Path
from dataclasses import dataclass
from ws06b import broker as file
from ws06d import broker as reg
from wsbroker import ProtocolError
from ws08a import broker as audio
from wsaudio import wav_bytes
from runtime.session_lifetime import SessionLifetime
CHILD=Path(__file__).resolve().parents[1]/'build/ws09a/child'
class Session:
    request_limit = file.MAX_REQUESTS
    def __init__(self, files, grants, registry, sound, user, app):
        self.seq = 0
        self.done = False
        self.handles = {}
        self._lifetime = SessionLifetime()
        self.file = self._lifetime.acquire(
            'files', lambda: file.Session(files, grants), lambda session: session.close())
        self.reg = self._lifetime.acquire(
            'registry', lambda: reg.Session(registry, user, app), lambda session: session.close())
        self.audio = self._lifetime.acquire(
            'audio', lambda: audio.Session(sound), lambda session: session.close())

    @property
    def closed(self):
        return self._lifetime.closed

    def close(self):
        try:
            self._lifetime.close()
        finally:
            self.handles.clear()

    def dispatch(self,raw):
        if self.closed or self.done or self.seq>=self.request_limit:raise ProtocolError('state')
        if type(raw) is not bytes or len(raw)!=file.PACKET.size:raise ProtocolError('size')
        m,v,op,seq,a,b,data=file.PACKET.unpack(raw)
        if (m,v,seq)!=(file.MAGIC,file.VERSION,self.seq+1):raise ProtocolError('header')
        if op==file.DONE:
            if a!=42 or b or any(data) or self.handles or self.file.handles or self.reg.handles or self.audio.h is not None:raise ProtocolError('result or leaked handle')
            self.seq=seq;self.done=True
            return file.packet(op,seq,0,1)
        if op in (file.OPEN,file.OPEN_W,file.READ_FILE,file.WRITE_FILE,file.CLOSE_FILE,file.SYNC_FILE,file.SEEK_FILE):
            backend=self.file;tag=0;opening=op in (file.OPEN,file.OPEN_W);closing=op==file.CLOSE_FILE
        elif reg.CREATE<=op<=reg.CLOSE:
            backend=self.reg;tag=1;opening=op in (reg.CREATE,reg.OPEN);closing=op==reg.CLOSE
        elif audio.OPEN<=op<=audio.CLOSE:
            backend=self.audio;tag=2;opening=op==audio.OPEN;closing=op==audio.CLOSE
        else:raise ProtocolError('operation')
        original=a
        if not opening:
            item=self.handles.get(a)
            if item is None or item[0]!=tag:
                # Still validate the operation framing in the proper backend.
                a=0
            else:a=item[1]
        response=backend.dispatch(file.packet(op,backend.seq+1,a,b,data))
        _,_,_,_,status,value,payload=file.PACKET.unpack(response)
        self.seq=seq
        if not status and opening:
            if not 0<value<2**61:raise ProtocolError('backend handle range')
            public=value*4+tag
            if public in self.handles:raise ProtocolError('duplicate handle')
            self.handles[public]=(tag,value);value=public
        elif not status and closing:
            del self.handles[original]
        return file.packet(op,seq,status,value,payload)
@dataclass(frozen=True)
class Result:
    requests:int
    file_remaining:tuple
    registry_remaining:tuple
    audio_remaining:tuple
    wav:bytes
def run(files,grants,registry,sound,user='Alice',app='App',mode='normal'):
    if mode not in ('normal','trap'):raise ValueError('fixed fixture mode')
    session=Session(files,grants,registry,sound,user,app)
    try:
        with subprocess.Popen([str(CHILD),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
            deadline=time.monotonic()+file.TIMEOUT
            try:
                infd=child.stdin.fileno();outfd=child.stdout.fileno()
                os.set_blocking(infd,False);os.set_blocking(outfd,False)
                while not session.done:file.write_packet(infd,session.dispatch(file.read_packet(outfd,deadline)),deadline)
                child.stdin.close()
                if child.wait(timeout=max(0,deadline-time.monotonic())):raise ProtocolError('child failed')
                file.io_ready(outfd,selectors.EVENT_READ,deadline)
                if os.read(outfd,1):raise ProtocolError('extra output')
            except subprocess.TimeoutExpired as exc:raise ProtocolError('deadline') from exc
            finally:
                if child.poll() is None:
                    try:os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    child.wait()
    finally:session.close()
    if session.audio.format is None:raise ProtocolError('no audio')
    return Result(session.seq,files.counts(),registry.counts(),sound.counts(),wav_bytes(session.audio.format,bytes(session.audio.capture)))
