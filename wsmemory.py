"""Non-executable guest-address model, not an OS allocator or sandbox."""
from dataclasses import dataclass, field
from threading import RLock

PAGE=4096
GRAN=65536
LOW=GRAN
HIGH=1<<47
MAX_RESERVED=64*1024*1024
MAX_COMMITTED=16*1024*1024
MAX_REGIONS=1024
NONE,READ,READWRITE=0,1,3

class MemoryErrorWS(ValueError):
    pass

def require(cond,reason):
    if not cond: raise MemoryErrorWS(reason)

def rounded(size,alignment):
    require(type(size) is int and 0<size<=MAX_RESERVED,'size')
    return (size+alignment-1)//alignment*alignment

def protection(value):
    require(type(value) is int and value in (NONE,READ,READWRITE),'protection')

@dataclass
class _Page:
    protection: int
    data: bytearray=field(default_factory=lambda:bytearray(PAGE))

@dataclass
class _Region:
    size: int
    pages: dict=field(default_factory=dict)

class AddressSpace:
    """One session, model addresses only. All mutations serialized."""
    def __init__(self,*,reserved_budget=MAX_RESERVED,committed_budget=MAX_COMMITTED):
        require(type(reserved_budget) is int and GRAN<=reserved_budget<=MAX_RESERVED,'reserved budget')
        require(type(committed_budget) is int and PAGE<=committed_budget<=MAX_COMMITTED,'committed budget')
        self._rb=reserved_budget
        self._cb=committed_budget
        self._regions={}
        self._reserved=0
        self._committed=0
        self._closed=False
        self._lock=RLock()

    def _active(self):
        require(not self._closed,'closed address space')

    def reserve(self,size,base=None):
        size=rounded(size,PAGE)
        with self._lock:
            self._active()
            require(self._reserved+size<=self._rb and len(self._regions)<MAX_REGIONS,'reserve budget')
            ranges=sorted((b,b+r.size) for b,r in self._regions.items())
            if base is None:
                base=LOW
                for lo,hi in ranges:
                    if base+size<=lo: break
                    if base<hi: base=(hi+GRAN-1)//GRAN*GRAN
            require(type(base) is int and LOW<=base<HIGH and base%GRAN==0 and base+size<=HIGH,'base')
            require(all(base+size<=lo or base>=hi for lo,hi in ranges),'address collision')
            self._regions[base]=_Region(size)
            self._reserved+=size
            return base

    def _range(self,addr,size,aligned=False):
        self._active()
        require(type(addr) is int and type(size) is int and LOW<=addr<HIGH and
                0<size<=MAX_RESERVED and addr+size<=HIGH,'range')
        if aligned:
            require(addr%PAGE==0 and size%PAGE==0,'page alignment')
        for base,r in self._regions.items():
            if base<=addr and addr+size<=base+r.size:
                start=(addr-base)//PAGE
                end=(addr+size-1-base)//PAGE+1
                return base,r,range(start,end)
        raise MemoryErrorWS('unreserved range')

    def commit(self,addr,size,prot=READWRITE):
        protection(prot)
        with self._lock:
            _,r,indices=self._range(addr,size,True)
            new=[n for n in indices if n not in r.pages]
            require(self._committed+len(new)*PAGE<=self._cb,'commit budget')
            # Existing pages retain contents and protection; new pages are zero.
            staged={n:_Page(prot) for n in new}
            r.pages.update(staged)
            self._committed+=len(new)*PAGE

    def protect(self,addr,size,prot):
        protection(prot)
        with self._lock:
            _,r,indices=self._range(addr,size,True)
            require(all(n in r.pages for n in indices),'uncommitted page')
            old=tuple(r.pages[n].protection for n in indices)
            for n in indices: r.pages[n].protection=prot
            return old

    def decommit(self,addr,size):
        with self._lock:
            _,r,indices=self._range(addr,size,True)
            for n in indices:
                if n in r.pages:
                    del r.pages[n]
                    self._committed-=PAGE

    def release(self,base):
        with self._lock:
            self._active()
            require(type(base) is int and base in self._regions,'reservation base')
            r=self._regions.pop(base)
            self._reserved-=r.size
            self._committed-=len(r.pages)*PAGE

    def _access(self,addr,size,rights):
        base,r,indices=self._range(addr,size)
        require(all(n in r.pages and r.pages[n].protection&rights==rights for n in indices),'access denied')
        pieces=[]
        for n in indices:
            lo=max(addr-base-n*PAGE,0)
            hi=min(addr+size-base-n*PAGE,PAGE)
            pieces.append((r.pages[n].data,lo,hi))
        return pieces

    def read(self,addr,size):
        with self._lock:
            return b''.join(bytes(data[lo:hi]) for data,lo,hi in self._access(addr,size,READ))

    def write(self,addr,data):
        require(type(data) is bytes,'immutable write data')
        with self._lock:
            pieces=self._access(addr,len(data),READWRITE)
            pos=0
            for target,lo,hi in pieces:
                n=hi-lo
                target[lo:hi]=data[pos:pos+n]
                pos+=n

    def counts(self):
        with self._lock: return len(self._regions),self._reserved,self._committed

    def close(self):
        with self._lock:
            self._regions.clear()
            self._reserved=self._committed=0
            self._closed=True
