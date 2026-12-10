"""Fixed trusted fixture supervisor and file IPC v3. No executable path input."""
import errno
import os
import selectors
import signal
import struct
import subprocess
import time
from pathlib import Path
from dataclasses import dataclass
from wsfiles import FileBroker, FileError, READ, WRITE
from wsbroker import ProtocolError

CHILD=Path(__file__).resolve().parents[1]/'build/ws06b/child'
MAGIC=0x33505357
VERSION=3
CAP=256
PACKET=struct.Struct('<IIIIQQ256s')
OPEN,READ_FILE,WRITE_FILE,CLOSE_FILE,SYNC_FILE,SEEK_FILE,DONE,OPEN_W=range(1,9)
MAX_REQUESTS=64
TIMEOUT=4.0
def packet(op,seq,a=0,b=0,data=b''):
    if type(data) is not bytes or len(data)>CAP: raise ProtocolError('payload')
    return PACKET.pack(MAGIC,VERSION,op,seq,a,b,data)
def io_ready(fd,event,deadline):
    with selectors.DefaultSelector() as sel:
        sel.register(fd,event)
        left=deadline-time.monotonic()
        if left<=0 or not sel.select(left): raise ProtocolError('deadline')
def read_packet(fd,deadline):
    raw=bytearray()
    while len(raw)<PACKET.size:
        io_ready(fd,selectors.EVENT_READ,deadline)
        try: block=os.read(fd,PACKET.size-len(raw))
        except BlockingIOError: continue
        if not block: raise ProtocolError('truncated packet')
        raw.extend(block)
    return bytes(raw)
def write_packet(fd,data,deadline):
    while data:
        io_ready(fd,selectors.EVENT_WRITE,deadline)
        try:n=os.write(fd,data)
        except BlockingIOError:continue
        except BrokenPipeError as exc:raise ProtocolError('broken pipe') from exc
        if n<=0:raise ProtocolError('response write')
        data=data[n:]

class Session:
    def __init__(self,table,grants):
        self.table=table;self.sid=table.open_session(grants)
        self.seq=0;self.closed=False;self.done=False;self.handles=set()
    def close(self):
        if not self.closed:
            self.table.close_session(self.sid);self.handles.clear();self.closed=True
    def dispatch(self,raw):
        if self.closed or self.done or self.seq>=MAX_REQUESTS:raise ProtocolError('session state')
        if type(raw) is not bytes or len(raw)!=PACKET.size:raise ProtocolError('packet size')
        m,v,op,seq,a,b,data=PACKET.unpack(raw)
        if (m,v,seq)!=(MAGIC,VERSION,self.seq+1) or op not in range(1,9):raise ProtocolError('header')
        path=None
        if op in (OPEN,OPEN_W):
            if a not in (READ,WRITE,READ|WRITE) or b not in (0,1):raise ProtocolError('open flags')
            if op==OPEN:
                name,sep,tail=data.partition(b'\0')
                if not name or not sep or any(tail):raise ProtocolError('path framing')
                encoding='ascii'
            else:
                end=next((i for i in range(0,CAP,2) if data[i:i+2]==b'\0\0'),-1)
                if end<=0 or any(data[end+2:]):raise ProtocolError('wide path framing')
                name=data[:end];encoding='utf-16-le'
            try:path=name.decode(encoding)
            except UnicodeDecodeError as exc:raise ProtocolError('path encoding') from exc
        elif op==WRITE_FILE:
            if b>CAP or any(data[b:]):raise ProtocolError('write framing')
        elif any(data) or (op==READ_FILE and b>CAP) or (op==SEEK_FILE and b>0x7fffffffffffffff) or (op in (CLOSE_FILE,SYNC_FILE,DONE) and b):
            raise ProtocolError('arguments')
        if op==DONE and (a!=42 or self.handles):raise ProtocolError('fixture result or leaked handle')
        self.seq=seq
        try:
            if op in (OPEN,OPEN_W):
                value=self.table.open(self.sid,path,a,create=bool(b))
                self.handles.add(value)
            elif op==DONE:
                self.done=True;value=1
            else:
                if a not in self.handles:return packet(op,seq,6)
                if op==READ_FILE:
                    block=self.table.read(self.sid,a,b)
                    return packet(op,seq,0,len(block),block)
                if op==WRITE_FILE:value=self.table.write(self.sid,a,data[:b])
                elif op==CLOSE_FILE:self.table.close(self.sid,a);self.handles.remove(a);value=1
                elif op==SYNC_FILE:self.table.sync(self.sid,a);value=1
                else:value=self.table.seek(self.sid,a,b)
            return packet(op,seq,0,value)
        except FileError:
            return packet(op,seq,5)
        except OSError as exc:
            code={errno.ENOENT:2,errno.EEXIST:80,errno.EACCES:5,errno.EPERM:5,errno.ELOOP:5,errno.ENOTDIR:3}.get(exc.errno,31)
            return packet(op,seq,code)

@dataclass(frozen=True)
class Result:
    requests:int
    remaining:tuple

def run(grants,mode='normal',*,table=None):
    if mode not in ('normal','trap'):raise ValueError('fixed fixture mode')
    if table is None:table=FileBroker()
    session=Session(table,grants)
    try:
        with subprocess.Popen([str(CHILD),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
            deadline=time.monotonic()+TIMEOUT
            try:
                infd=child.stdin.fileno();outfd=child.stdout.fileno()
                os.set_blocking(infd,False);os.set_blocking(outfd,False)
                while not session.done:
                    write_packet(infd,session.dispatch(read_packet(outfd,deadline)),deadline)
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
    finally:session.close()
    return Result(session.seq,table.counts())
