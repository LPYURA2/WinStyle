"""Restricted window API broker, fixed owned fixture. Host input is not a guest operation."""
import os,selectors,signal,struct,subprocess,time
from pathlib import Path
from dataclasses import dataclass
from runtime import wire
from runtime.wire import Operation
from ws06d.broker import wide
from wsbroker import ProtocolError
from wswindows import WindowService,WindowError,WM_LBUTTONDOWN
CHILD=Path(__file__).resolve().parents[1]/'build/ws07c/child'
CREATE = Operation.GUI_CREATE.value
SHOW = Operation.GUI_SHOW.value
GETDC = Operation.GUI_GETDC.value
RELEASEDC = Operation.GUI_RELEASEDC.value
PIXEL = Operation.GUI_PIXEL.value
PEEK = Operation.GUI_PEEK.value
DESTROY = Operation.GUI_DESTROY.value
DONE = Operation.GUI_COMPLETE.value
BLIT = Operation.GUI_BLIT.value
FRAME_BEGIN = Operation.GUI_FRAME_BEGIN.value
FRAME_CHUNK = Operation.GUI_FRAME_CHUNK.value
FRAME_COMMIT = Operation.GUI_FRAME_COMMIT.value
SHARED_PRESENT = Operation.GUI_SHARED_PRESENT.value
SET_TIMER = Operation.GUI_SET_TIMER.value
KILL_TIMER = Operation.GUI_KILL_TIMER.value
SHARED_SIZE=256000
MSG=struct.Struct('<QIIQQIiiI')
class Session:
    def __init__(self,service,*,frame=False,shared=None,timers=False):
        self.service=service;self.sid=service.session()
        self.timers=timers;self.frame=frame;self.pending=None;self.shared=shared
        self.windows={};self.dcs={};self.next=1
        self.seq=0;self.done=False;self.closed=False
    def close(self):
        if not self.closed:
            self.service.close_session(self.sid);self.windows.clear();self.dcs.clear();self.pending=None;self.shared=None;self.closed=True
    def frame_request(self,op,seq,a,b,data):
        if not self.frame:raise ProtocolError('frame disabled')
        if op==FRAME_BEGIN:
            x,y,w,h=struct.unpack_from('<iiII',data)
            if self.pending is not None or b or any(data[16:]) or not 1<=w<=320 or not 1<=h<=200:raise ProtocolError('frame header')
            self.seq=seq
            if a not in self.dcs:return wire.packet(op,seq,6)
            self.pending=(a,x,y,w,h,bytearray())
            return wire.packet(op,seq)
        if self.pending is None:raise ProtocolError('no frame')
        dc,x,y,w,h,buf=self.pending
        total=w*h*4
        if a!=dc:raise ProtocolError('frame DC')
        if op==FRAME_CHUNK:
            n=min(wire.CAP,total-len(buf))
            if b!=len(buf) or n<=0 or any(data[n:]):raise ProtocolError('frame offset or padding')
            buf.extend(data[:n]);self.seq=seq
            return wire.packet(op,seq)
        if b or any(data) or len(buf)!=total:raise ProtocolError('incomplete frame')
        self.service.blit(self.sid,self.dcs[dc],x,y,w,h,bytes(buf))
        self.pending=None;self.seq=seq
        return wire.packet(op,seq,0,h)
    def dispatch(self,raw):
        if self.closed or self.done or self.seq>=(2048 if self.frame else wire.MAX_REQUESTS):raise ProtocolError('state')
        if type(raw) is not bytes or len(raw)!=wire.PACKET.size:raise ProtocolError('size')
        m,v,op,seq,a,b,data=wire.PACKET.unpack(raw)
        if (m,v,seq)!=(wire.MAGIC,wire.VERSION,self.seq+1) or not (CREATE<=op<=(SHARED_PRESENT if self.shared is not None else (FRAME_COMMIT if self.frame else BLIT)) or (self.timers and op in (SET_TIMER,KILL_TIMER))):raise ProtocolError('header')
        if self.pending is not None and op not in (FRAME_CHUNK,FRAME_COMMIT):raise ProtocolError('frame in progress')
        if op in (FRAME_BEGIN,FRAME_CHUNK,FRAME_COMMIT):
            return self.frame_request(op,seq,a,b,data)
        if op in (SET_TIMER,KILL_TIMER):
            interval=struct.unpack_from('<I',data)[0]
            if any(data[4:]) or (op==KILL_TIMER and interval):raise ProtocolError('timer framing')
            self.seq=seq
            if a%2 or a//2 not in self.windows:return wire.packet(op,seq,6)
            try:
                value=self.service.set_timer(self.sid,a//2,b,interval) if op==SET_TIMER else int(self.service.kill_timer(self.sid,a//2,b))
                return wire.packet(op,seq,0,value)
            except WindowError:return wire.packet(op,seq,87)
        if op==SHARED_PRESENT:
            x,y,w,h=struct.unpack_from('<iiII',data)
            if b or any(data[16:]) or not 1<=w<=320 or not 1<=h<=200 or w*h*4>len(self.shared):raise ProtocolError('shared frame header')
            self.seq=seq
            if a not in self.dcs:return wire.packet(op,seq,6)
            # Copy once before publication; the owned single-thread guest waits for the reply.
            pixels=bytes(self.shared[:w*h*4])
            try:self.service.blit(self.sid,self.dcs[a],x,y,w,h,pixels)
            except WindowError:return wire.packet(op,seq,87)
            return wire.packet(op,seq,0,h)
        title=None
        if op==CREATE:title=wide(data)
        elif op==PIXEL:
            if b>0xffffff or any(data[8:]):raise ProtocolError('pixel framing')
            x,y=struct.unpack_from('<II',data)
        elif op==BLIT:
            x,y,width,height=struct.unpack_from('<iiII',data)
            if b or not 1<=width<=60 or not 1<=height<=60 or width*height>60 or any(data[16+width*height*4:]):raise ProtocolError('bitmap framing')
        elif any(data) or (op not in (SHOW,RELEASEDC,PEEK) and b) or (op==PEEK and a):raise ProtocolError('arguments')
        if op==PEEK and b not in (0,1):raise ProtocolError('peek command')
        if op==SHOW and b not in (0,5):raise ProtocolError('show command')
        if op==DONE and (a!=42 or self.windows or self.dcs):raise ProtocolError('result or leaks')
        self.seq=seq
        try:
            if op==CREATE:
                h=self.service.create(self.sid,title,a,b);self.windows[h]=False;value=h*2
            elif op==DONE:self.done=True;value=1
            elif op==PEEK:
                msg=self.service.next_message(self.sid,remove=b==0)
                if msg is None:return wire.packet(op,seq)
                return wire.packet(op,seq,0,1,MSG.pack(msg.hwnd*2,msg.code,0,msg.wparam,msg.lparam,0,0,0,0))
            elif op==BLIT:
                h=self.dcs.get(a)
                if h is None:return wire.packet(op,seq,6)
                self.service.blit(self.sid,h,x,y,width,height,data[16:16+width*height*4]);value=height
            elif op==PIXEL:
                h=self.dcs.get(a)
                if h is None:return wire.packet(op,seq,6)
                w,ymax=self.service.size(self.sid,h)
                if x>=w or y>=ymax:return wire.packet(op,seq,87)
                rgb=((b&255)<<16)|(b&0xff00)|((b>>16)&255)
                self.service.fill(self.sid,h,x,y,1,1,rgb);value=b
            else:
                h=a//2
                if a%2 or h not in self.windows:return wire.packet(op,seq,6)
                if op==SHOW:
                    old=self.windows[h];self.service.show(self.sid,h,b==5);self.windows[h]=b==5;value=int(old)
                elif op==GETDC:
                    if len(self.dcs)>=256:return wire.packet(op,seq,8)
                    value=self.next*2+1;self.next+=1;self.dcs[value]=h
                elif op==RELEASEDC:
                    if self.dcs.get(b)!=h:return wire.packet(op,seq,6)
                    del self.dcs[b];value=1
                elif op==DESTROY:
                    self.service.destroy(self.sid,h);del self.windows[h]
                    self.dcs={k:v for k,v in self.dcs.items() if v!=h};value=1
            return wire.packet(op,seq,0,value)
        except WindowError:return wire.packet(op,seq,87)
@dataclass(frozen=True)
class Result:
    requests:int
    remaining:tuple
    snapshot:tuple
def run(service,mode='normal',*,adapter=None,raster=False,frame=False,shared=False,classes=False,timers=False):
    if type(timers) is not bool or (timers and (classes or shared or raster or frame)):raise ValueError('timer profile')
    if timers:return _run(service,mode,adapter=adapter,classes=True,timers=True)
    if type(classes) is not bool or (classes and (shared or raster or frame)):raise ValueError('profile')
    if classes:return _run(service,mode,adapter=adapter,classes=True)
    if type(shared) is not bool or (shared and (raster or frame)):raise ValueError('profile')
    if not shared:return _run(service,mode,adapter=adapter,raster=raster,frame=frame)
    import fcntl,mmap
    fd=os.memfd_create('winstyle-frame',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        os.ftruncate(fd,SHARED_SIZE)
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL)
        with mmap.mmap(fd,SHARED_SIZE,access=mmap.ACCESS_READ) as area:
            return _run(service,mode,adapter=adapter,shared_area=area,shared_fd=fd)
    finally:os.close(fd)

def _run(service,mode='normal',*,adapter=None,raster=False,frame=False,shared_area=None,shared_fd=None,classes=False,timers=False):
    if mode not in ('normal','trap'):raise ValueError('fixed fixture mode')
    if type(raster) is not bool or type(frame) is not bool or (frame and raster):raise ValueError('profile')
    child_path=CHILD.parent.parent/'ws07f'/'child' if frame else (CHILD.parent.parent/'ws07e'/'child' if raster else CHILD)
    if classes:child_path=CHILD.parent.parent/'ws07h'/'child'
    if timers:child_path=CHILD.parent.parent/'ws07i'/'child'
    if shared_area is not None:child_path=CHILD.parent.parent/'ws07g'/'child'
    args=[str(child_path),mode]+([str(shared_fd)] if shared_fd is not None else [])
    session=Session(service,frame=frame,shared=shared_area,timers=timers);snapshot=None
    try:
        with subprocess.Popen(args,pass_fds=(() if shared_fd is None else (shared_fd,)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
            deadline=time.monotonic()+(10.0 if frame else wire.TIMEOUT)
            try:
                infd=child.stdin.fileno();outfd=child.stdout.fileno()
                os.set_blocking(infd,False);os.set_blocking(outfd,False)
                while not session.done:
                    raw=wire.read_packet(outfd,deadline)
                    _,_,op,_,a,b,_=wire.PACKET.unpack(raw)
                    if op==DESTROY and a%2==0 and a//2 in session.windows:snapshot=service.host_snapshot(a//2)
                    response=session.dispatch(raw)
                    status=wire.PACKET.unpack(response)[4]
                    if adapter is not None and status==0 and op not in (FRAME_BEGIN,FRAME_CHUNK):
                        adapter.after_request(session,op,a,b)
                    if adapter is None and op==SHOW and b==5 and wire.PACKET.unpack(response)[4]==0:
                        service.host_focus(a//2);service.host_key(a//2,65,True)
                        service.host_mouse(a//2,1,2,WM_LBUTTONDOWN)
                    wire.write_packet(infd,response,deadline)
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
    finally:
        try:
            if adapter is not None:adapter.detach_all()
        finally:session.close()
    return Result(session.seq,service.counts(),snapshot)
