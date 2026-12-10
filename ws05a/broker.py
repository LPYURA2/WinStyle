"""Fixed combined fixture supervisor. Never accepts an executable path."""
from pathlib import Path
import os
import signal
import subprocess
import time
from wsresources import ResourceTable
from wsbroker import ProtocolError
from wsevents import Session, Result, packet, read_packet, PACKET, MAGIC, VERSION, MAX_REQUESTS, TIMEOUT

CHILD=Path(__file__).resolve().parents[1]/'build/ws05a/child'
GET_PID=7
MODES=('normal','trap','readonly','stale')

class UnifiedSession(Session):
    def __init__(self,table,pid):
        if type(pid) is not int or not 1<=pid<=0xffffffff:
            raise ProtocolError('child identity')
        super().__init__(table)
        self.pid=pid
    def dispatch(self,raw):
        if type(raw) is bytes and len(raw)==PACKET.size:
            magic,version,op,seq,a,b=PACKET.unpack(raw)
            if op==GET_PID:
                if self.closed or self.done or self.seq>=MAX_REQUESTS:
                    raise ProtocolError('session state')
                if (magic,version,seq)!=(MAGIC,VERSION,self.seq+1) or a or b:
                    raise ProtocolError('PID request')
                self.seq=seq
                return packet(op,seq,0,self.pid)
        return super().dispatch(raw)

def run(mode='normal',*,table=None):
    if mode not in MODES: raise ValueError('fixed fixture mode required')
    if table is None: table=ResourceTable()
    session=None
    with subprocess.Popen([str(CHILD),mode],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,bufsize=0,close_fds=True,
                          start_new_session=True,env={'LC_ALL':'C'}) as child:
        deadline=time.monotonic()+TIMEOUT
        try:
            session=UnifiedSession(table,child.pid)
            while not session.done:
                raw=read_packet(child.stdout.fileno(),deadline)
                response=session.dispatch(raw)
                if child.stdin.write(response)!=PACKET.size:
                    raise ProtocolError('response write')
            child.stdin.close()
            if child.wait(timeout=max(0,deadline-time.monotonic())):
                raise ProtocolError('child failed')
            if child.stdout.read(1): raise ProtocolError('extra output')
        except subprocess.TimeoutExpired as exc:
            raise ProtocolError('deadline') from exc
        finally:
            if child.poll() is None:
                try: os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                child.wait()
            if session is not None: session.close()
    return Result(session.seq,table.counts())
