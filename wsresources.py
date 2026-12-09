"""Broker-side laboratory object table. No host files, FDs, or devices."""
from dataclasses import dataclass
from threading import RLock

READ=1
SIGNAL=2
ALL=READ|SIGNAL
MAX_HANDLES=1024
MAX_ID=(1<<64)-1

class ResourceError(ValueError):
    pass

def require(cond, reason):
    if not cond:
        raise ResourceError(reason)

@dataclass
class _Event:
    signaled: bool

@dataclass(frozen=True)
class _Handle:
    owner: int
    rights: int
    event: _Event

class ResourceTable:
    """One broker lifetime. Session identity must come from trusted transport."""
    def __init__(self, *, capacity=MAX_HANDLES):
        require(type(capacity) is int and 1<=capacity<=MAX_HANDLES,'capacity')
        self._capacity=capacity
        self._lock=RLock()
        self._next_session=1
        self._next_handle=1
        self._sessions={}
        self._handles={}

    def open_session(self):
        with self._lock:
            require(len(self._sessions)<self._capacity,'session budget')
            require(self._next_session<=MAX_ID,'session exhaustion')
            sid=self._next_session
            self._next_session+=1
            self._sessions[sid]=set()
            return sid

    def _session(self,sid):
        require(type(sid) is int and sid in self._sessions,'unknown session')
        return self._sessions[sid]

    def _lookup(self,sid,handle,rights=0):
        self._session(sid)
        require(type(handle) is int and handle in self._handles,'invalid handle')
        item=self._handles[handle]
        require(item.owner==sid,'foreign handle')
        require(item.rights&rights==rights,'access denied')
        return item

    def _add(self,sid,event,rights):
        owned=self._session(sid)
        require(len(self._handles)<self._capacity,'handle budget')
        require(self._next_handle<=MAX_ID,'handle exhaustion')
        handle=self._next_handle
        self._next_handle+=1
        self._handles[handle]=_Handle(sid,rights,event)
        owned.add(handle)
        return handle

    @staticmethod
    def _rights(rights):
        require(type(rights) is int and rights>0 and rights&~ALL==0,'invalid rights')

    def create_event(self,sid,*,signaled=False,rights=ALL):
        require(type(signaled) is bool,'invalid event state')
        self._rights(rights)
        with self._lock:
            return self._add(sid,_Event(signaled),rights)

    def duplicate(self,sid,handle,rights):
        self._rights(rights)
        with self._lock:
            item=self._lookup(sid,handle,rights)
            return self._add(sid,item.event,rights)

    def query(self,sid,handle):
        with self._lock:
            return self._lookup(sid,handle,READ).event.signaled

    def set(self,sid,handle,signaled):
        require(type(signaled) is bool,'invalid event state')
        with self._lock:
            self._lookup(sid,handle,SIGNAL).event.signaled=signaled

    def close(self,sid,handle):
        with self._lock:
            self._lookup(sid,handle)
            del self._handles[handle]
            self._sessions[sid].remove(handle)

    def close_session(self,sid):
        with self._lock:
            owned=self._session(sid)
            for handle in owned:
                del self._handles[handle]
            del self._sessions[sid]

    def counts(self):
        with self._lock:
            return (len(self._sessions),len(self._handles))
