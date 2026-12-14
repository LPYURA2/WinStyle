"""Scoped registry RPC for fixed owned PE only. Shares bounded pipe transport."""
import os,selectors,signal,subprocess,time
from pathlib import Path
from runtime.wire import packet,PACKET,MAGIC,VERSION,CAP,MAX_REQUESTS,TIMEOUT,read_packet,write_packet,io_ready,Operation
from ws06b.broker import Result
from wsbroker import ProtocolError
from wsregistry import RegistryError
CHILD=Path(__file__).resolve().parents[1]/'build/ws06d/child'
CREATE = Operation.REG_CREATE.value
OPEN = Operation.REG_OPEN.value
SET = Operation.REG_SET.value
QUERY = Operation.REG_QUERY.value
DELETE = Operation.REG_DELETE.value
CLOSE = Operation.REG_CLOSE.value
DONE = Operation.REG_COMPLETE.value
def wide(data,empty=False):
    end=next((i for i in range(0,len(data),2) if data[i:i+2]==b'\0\0'),-1)
    if end<0 or (not empty and end==0) or any(data[end+2:]):raise ProtocolError('wide framing')
    try:return data[:end].decode('utf-16-le')
    except UnicodeDecodeError as exc:raise ProtocolError('wide encoding') from exc
class Session:
    def __init__(self,table,user,app,*,writable=True):
        self.table=table;self.sid=table.session(user,app,writable=writable)
        self.writable=writable;self.handles={};self.seq=0;self.closed=False;self.done=False
    def close(self):
        if not self.closed:
            self.table.close_session(self.sid);self.handles.clear();self.closed=True
    def dispatch(self,raw):
        if self.closed or self.done or self.seq>=MAX_REQUESTS:raise ProtocolError('state')
        if type(raw) is not bytes or len(raw)!=PACKET.size:raise ProtocolError('size')
        m,v,op,seq,a,b,data=PACKET.unpack(raw)
        if (m,v,seq)!=(MAGIC,VERSION,self.seq+1) or not CREATE<=op<=DONE:raise ProtocolError('header')
        n=None
        if op in (CREATE,OPEN):
            if a not in (1,3) or b:raise ProtocolError('access')
            n=wide(data)
        elif op==SET:
            size=b&0xffffffff;kind=b>>32
            if size>128 or any(data[128+size:]):raise ProtocolError('value framing')
            n=wide(data[:128],True)
        elif op in (QUERY,DELETE):
            if b:raise ProtocolError('reserved')
            n=wide(data,True)
        elif b or any(data):raise ProtocolError('reserved')
        if op==DONE and (a!=42 or self.handles):raise ProtocolError('result or leaked handle')
        self.seq=seq
        try:
            if op in (CREATE,OPEN):
                if (op==CREATE or a&2) and not self.writable:return packet(op,seq,5)
                h=self.table.open(self.sid,n,create=op==CREATE)
                self.handles[h]=a;return packet(op,seq,0,h)
            if op==DONE:
                self.done=True;return packet(op,seq,0,1)
            if a not in self.handles:return packet(op,seq,6)
            if op in (SET,DELETE) and not self.handles[a]&2:return packet(op,seq,5)
            if op==SET:self.table.set(self.sid,a,n,kind,data[128:128+size])
            elif op==QUERY:
                kind,value=self.table.query(self.sid,a,n)
                if len(value)>CAP:return packet(op,seq,234)
                return packet(op,seq,0,(kind<<32)|len(value),value)
            elif op==DELETE:self.table.delete_value(self.sid,a,n)
            elif op==CLOSE:self.table.close(self.sid,a);del self.handles[a]
            return packet(op,seq)
        except RegistryError as exc:
            code=2 if str(exc) in ('key missing','value missing') else 87
            return packet(op,seq,code)

def run(table,user='Alice',app='App',mode='write'):
    if mode not in ('write','read','trap'):raise ValueError('fixed fixture mode')
    session=Session(table,user,app)
    try:
        with subprocess.Popen([str(CHILD),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True,start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
            deadline=time.monotonic()+TIMEOUT
            try:
                infd=child.stdin.fileno();outfd=child.stdout.fileno()
                os.set_blocking(infd,False);os.set_blocking(outfd,False)
                while not session.done:write_packet(infd,session.dispatch(read_packet(outfd,deadline)),deadline)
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
