"""Fixed trusted PE lab broker; no arbitrary launcher or general resource access."""
from dataclasses import dataclass
from pathlib import Path
import os
import selectors
import signal
import struct
import subprocess
import time

CHILD = Path(__file__).resolve().parent / 'build/ws03d/child'
MAGIC = 0x31505357
VERSION = 1
GET_PID = 1
FRAME = struct.Struct('<III')
TIMEOUT = 4.0

from runtime.protocol_error import ProtocolError

def frame(value):
    return FRAME.pack(MAGIC, VERSION, value)

def decode(data):
    if type(data) is not bytes or len(data)!=FRAME.size:
        raise ProtocolError('frame size')
    magic, version, value = FRAME.unpack(data)
    if magic!=MAGIC or version!=VERSION:
        raise ProtocolError('frame header')
    return value

def answer(request, child_pid):
    if decode(request)!=GET_PID:
        raise ProtocolError('unknown operation')
    if type(child_pid) is not int or not 1<=child_pid<=0xffffffff-7:
        raise ProtocolError('child identity')
    return frame(child_pid)

def read_exact(fd, length, deadline):
    if not 0<=length<=FRAME.size:
        raise ProtocolError('read budget')
    result=bytearray()
    with selectors.DefaultSelector() as sel:
        sel.register(fd,selectors.EVENT_READ)
        while len(result)<length:
            left=deadline-time.monotonic()
            if left<=0 or not sel.select(left):
                raise ProtocolError('deadline')
            block=os.read(fd,length-len(result))
            if not block:
                raise ProtocolError('truncated frame')
            result.extend(block)
    return bytes(result)

@dataclass(frozen=True)
class Result:
    child_pid: int
    value: int
    requests: int

def run():
    # The broker owns the process identity; no PID is accepted from a request.
    with subprocess.Popen([str(CHILD)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,close_fds=True,
                          start_new_session=True,bufsize=0,env={'LC_ALL':'C'}) as child:
        deadline=time.monotonic()+TIMEOUT
        try:
            request=read_exact(child.stdout.fileno(),FRAME.size,deadline)
            response=answer(request,child.pid)
            if child.stdin.write(response)!=FRAME.size:
                raise ProtocolError('response write')
            child.stdin.close()
            value=decode(read_exact(child.stdout.fileno(),FRAME.size,deadline))
            if value!=child.pid+7:
                raise ProtocolError('result mismatch')
            if child.wait(timeout=max(0,deadline-time.monotonic()))!=0:
                raise ProtocolError('child failed')
            if child.stdout.read(1):
                raise ProtocolError('extra output')
            return Result(child.pid,value,1)
        except subprocess.TimeoutExpired as exc:
            raise ProtocolError('deadline') from exc
        finally:
            if child.poll() is None:
                try:
                    os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
