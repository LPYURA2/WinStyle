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
from runtime.request_routing import ServiceRoute, decode_request
CHILD=Path(__file__).resolve().parents[1]/'build/ws09a/child'
# Explicit routing table: completion is handled by the session, not a backend.
SERVICE_ROUTES = {
    file.OPEN: ServiceRoute('file', 0, opens_handle=True),
    file.OPEN_W: ServiceRoute('file', 0, opens_handle=True),
    file.READ_FILE: ServiceRoute('file', 0),
    file.WRITE_FILE: ServiceRoute('file', 0),
    file.CLOSE_FILE: ServiceRoute('file', 0, closes_handle=True),
    file.SYNC_FILE: ServiceRoute('file', 0),
    file.SEEK_FILE: ServiceRoute('file', 0),
    reg.CREATE: ServiceRoute('reg', 1, opens_handle=True),
    reg.OPEN: ServiceRoute('reg', 1, opens_handle=True),
    reg.SET: ServiceRoute('reg', 1),
    reg.QUERY: ServiceRoute('reg', 1),
    reg.DELETE: ServiceRoute('reg', 1),
    reg.CLOSE: ServiceRoute('reg', 1, closes_handle=True),
    audio.OPEN: ServiceRoute('audio', 2, opens_handle=True),
    audio.WRITE: ServiceRoute('audio', 2),
    audio.RESET: ServiceRoute('audio', 2),
    audio.CLOSE: ServiceRoute('audio', 2, closes_handle=True),
}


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

    def dispatch(self, raw):
        request = decode_request(
            raw, closed=self.closed, done=self.done,
            sequence=self.seq, request_limit=self.request_limit,
        )
        return self._route_request(request)

    def _check_completion(self):
        if self.handles or self.file.handles or self.reg.handles or self.audio.h is not None:
            raise ProtocolError('result or leaked handle')

    def _route_request(self, request):
        op, seq = request.operation, request.sequence
        a, b, data = request.first, request.second, request.payload
        if op == file.DONE:
            self._check_completion()
            if a != 42 or b or any(data):
                raise ProtocolError('result or leaked handle')
            self.seq = seq
            self.done = True
            return file.packet(op, seq, 0, 1)
        route = SERVICE_ROUTES.get(op)
        if route is None:
            raise ProtocolError('operation')
        return self._dispatch_service(request, route)

    def _dispatch_service(self, request, route):
        backend = getattr(self, route.backend)
        original = request.first
        handle = original
        if not route.opens_handle:
            item = self.handles.get(original)
            # Even invalid handles go through the selected backend's framing checks.
            handle = item[1] if item is not None and item[0] == route.tag else 0
        response = backend.dispatch(file.packet(
            request.operation, backend.seq + 1, handle, request.second, request.payload))
        _, _, _, _, status, value, payload = file.PACKET.unpack(response)
        self.seq = request.sequence
        if not status and route.opens_handle:
            if not 0 < value < 2**61:
                raise ProtocolError('backend handle range')
            public = value * 4 + route.tag
            if public in self.handles:
                raise ProtocolError('duplicate handle')
            self.handles[public] = (route.tag, value)
            value = public
        elif not status and route.closes_handle:
            del self.handles[original]
        return file.packet(request.operation, request.sequence, status, value, payload)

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
