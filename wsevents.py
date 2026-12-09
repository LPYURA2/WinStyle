"""Version-2 laboratory event IPC, owned fixed PE only."""
from dataclasses import dataclass
from pathlib import Path
import os
import selectors
import signal
import struct
import subprocess
import time
from wsresources import ResourceTable, ResourceError
from wsbroker import ProtocolError

CHILD=Path(__file__).resolve().parent/'build/ws03f/child'
MAGIC=0x32505357
VERSION=2
CREATE,SET,RESET,WAIT,CLOSE,DONE=range(1,7)
PACKET=struct.Struct('<IIIIQQ')
MAX_REQUESTS=32
TIMEOUT=4.0

def packet(op,seq,a=0,b=0):
    return PACKET.pack(MAGIC,VERSION,op,seq,a,b)

def read_packet(fd,deadline):
    result=bytearray()
    with selectors.DefaultSelector() as sel:
        sel.register(fd,selectors.EVENT_READ)
        while len(result)<PACKET.size:
            left=deadline-time.monotonic()
            if left<=0 or not sel.select(left):
                raise ProtocolError('deadline')
            block=os.read(fd,PACKET.size-len(result))
            if not block:
                raise ProtocolError('truncated packet')
            result.extend(block)
    return bytes(result)

class Session:
    def __init__(self,table):
        self.table=table
        self.sid=table.open_session()
        self.seq=0
        self.done=False
        self.closed=False
    def close(self):
        if not self.closed:
            self.table.close_session(self.sid)
            self.closed=True
    def dispatch(self,raw):
        if self.closed or self.done or self.seq>=MAX_REQUESTS:
            raise ProtocolError('session state')
        if type(raw) is not bytes or len(raw)!=PACKET.size:
            raise ProtocolError('packet size')
        magic,version,op,seq,a,b=PACKET.unpack(raw)
        if magic!=MAGIC or version!=VERSION or seq!=self.seq+1:
            raise ProtocolError('packet header or sequence')
        if op not in (CREATE,SET,RESET,WAIT,CLOSE,DONE) or b or (op==CREATE and a>1):
            raise ProtocolError('unsupported request')
        if op==DONE and a!=42:
            raise ProtocolError('fixture result')
        self.seq=seq
        try:
            if op==CREATE: value=self.table.create_event(self.sid,signaled=bool(a))
            elif op==SET: self.table.set(self.sid,a,True);value=1
            elif op==RESET: self.table.set(self.sid,a,False);value=1
            elif op==WAIT: value=0 if self.table.query(self.sid,a) else 258
            elif op==CLOSE: self.table.close(self.sid,a);value=1
            else:
                self.done=True
                value=1
            return packet(op,seq,0,value)
        except ResourceError:
            return packet(op,seq,1,0)

@dataclass(frozen=True)
class Result:
    requests: int
    remaining: tuple[int,int]

def run():
    table=ResourceTable()
    session=Session(table)
    try:
        with subprocess.Popen([str(CHILD)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL,bufsize=0,close_fds=True,
                              start_new_session=True,env={'LC_ALL':'C'}) as child:
            deadline=time.monotonic()+TIMEOUT
            try:
                while not session.done:
                    raw=read_packet(child.stdout.fileno(),deadline)
                    response=session.dispatch(raw)
                    if child.stdin.write(response)!=PACKET.size:
                        raise ProtocolError('response write')
                child.stdin.close()
                if child.wait(timeout=max(0,deadline-time.monotonic())):
                    raise ProtocolError('child failed')
                if child.stdout.read(1):
                    raise ProtocolError('extra output')
            except subprocess.TimeoutExpired as exc:
                raise ProtocolError('deadline') from exc
            finally:
                if child.poll() is None:
                    try: os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                    child.wait()
    finally:
        session.close()
    return Result(session.seq,table.counts())
