"""Autonomous host file broker. Explicit trusted directory grants, real files.
Restricted Windows-style path profile. Linux test host, not StyleFS."""
import os
import re
import stat
from dataclasses import dataclass
from threading import RLock

MAX_PATH=1024
MAX_COMPONENTS=64
MAX_IO=1024*1024
MAX_HANDLES=1024
READ,WRITE=1,2
DEVICES={'CON','PRN','AUX','NUL','CONIN$','CONOUT$'}|{f'{p}{i}' for p in ('COM','LPT') for i in '123456789¹²³'}
class FileError(ValueError):
    pass
def require(ok,reason):
    if not ok: raise FileError(reason)

def split_path(path):
    require(type(path) is str and 3<=len(path)<=MAX_PATH,'path size')
    require(path[0].isascii() and path[0].isalpha() and path[1]==':' and path[2] in '\\/','absolute drive path')
    parts=path[3:].replace('/','\\').split('\\')
    require(1<=len(parts)<=MAX_COMPONENTS,'path components')
    for s in parts:
        require(0<len(s)<=255 and s not in ('.','..') and not s.endswith(('.', ' ')),'ambiguous component')
        require(not any(c in '<>:"|?*' or ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in s),'invalid component')
        require(s.split('.')[0].rstrip(' ').upper() not in DEVICES,'device')
        require(len(s.encode('utf-8'))<=255,'component encoding size')
    return path[0].upper(),tuple(parts)

@dataclass(frozen=True)
class Grant:
    drive: str
    prefix: tuple
    directory: str
    rights: int

@dataclass
class _Handle:
    fd: int
    owner: int
    rights: int

class FileBroker:
    def __init__(self):
        self._lock=RLock()
        self._next=1
        self._sessions={}
        self._handles={}
    def _id(self):
        require(self._next<=0xffffffffffffffff,'id exhaustion')
        i=self._next
        self._next+=1
        return i
    def open_session(self,grants):
        # The trusted host supplies grants; never accept them from a guest.
        with self._lock:
            require(type(grants) in (tuple,list) and 0<len(grants)<=64 and len(self._sessions)<64,'grant count')
            roots={}
            try:
                for g in grants:
                    require(type(g) is Grant and type(g.drive) is str and len(g.drive)==1 and g.drive.isascii() and g.drive.isalpha(),'grant drive')
                    require(type(g.prefix) is tuple and len(g.prefix)>0,'grant prefix')
                    d,p=split_path(g.drive+':\\'+'\\'.join(g.prefix))
                    require(p==g.prefix and type(g.rights) is int and g.rights in (READ,READ|WRITE),'grant rights')
                    key=(d,p)
                    require(key not in roots,'duplicate grant')
                    fd=os.open(g.directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
                    roots[key]=(fd,g.rights)
                sid=self._id()
                self._sessions[sid]=roots
                return sid
            except BaseException:
                for fd,_ in roots.values(): os.close(fd)
                raise
    def _resolve(self,sid,path,rights):
        require(type(sid) is int and sid in self._sessions,'session')
        d,p=split_path(path)
        matches=[(len(prefix),fd,r) for (drive,prefix),(fd,r) in self._sessions[sid].items()
                 if drive==d and p[:len(prefix)]==prefix]
        require(bool(matches),'path not granted')
        n,fd,r=max(matches)
        require(rights&r==rights and len(p)>n,'access denied')
        return fd,p[n:]
    def _parent(self,fd,parts):
        current=os.dup(fd)
        try:
            for s in parts[:-1]:
                new=os.open(s,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=current)
                os.close(current)
                current=new
            return current
        except BaseException:
            os.close(current)
            raise
    def open(self,sid,path,rights=READ,*,create=False):
        with self._lock:
            require(type(rights) is int and rights in (READ,WRITE,READ|WRITE) and type(create) is bool,'open flags')
            require(not create or rights&WRITE,'create requires write')
            require(len(self._handles)<MAX_HANDLES,'handle limit')
            root,parts=self._resolve(sid,path,rights)
            parent=self._parent(root,parts)
            fd=None
            try:
                mode={READ:os.O_RDONLY,WRITE:os.O_WRONLY,READ|WRITE:os.O_RDWR}[rights]
                flags=mode|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK
                if create: flags|=os.O_CREAT|os.O_EXCL
                fd=os.open(parts[-1],flags,0o600,dir_fd=parent)
                info=os.fstat(fd)
                require(stat.S_ISREG(info.st_mode) and info.st_nlink==1,'not a single-link regular file')
                h=self._id()
                self._handles[h]=_Handle(fd,sid,rights)
                fd=None
                return h
            finally:
                if fd is not None: os.close(fd)
                os.close(parent)
    def _handle(self,sid,h,rights=0):
        require(type(sid) is int and sid in self._sessions and type(h) is int,'handle identity')
        entry=self._handles.get(h)
        require(entry is not None and entry.owner==sid and entry.rights&rights==rights,'handle access')
        return entry.fd
    def read(self,sid,h,count):
        with self._lock:
            require(type(count) is int and 0<=count<=MAX_IO,'read size')
            return os.read(self._handle(sid,h,READ),count)
    def write(self,sid,h,data):
        with self._lock:
            require(type(data) is bytes and len(data)<=MAX_IO,'write size')
            return os.write(self._handle(sid,h,WRITE),data)
    def seek(self,sid,h,offset):
        with self._lock:
            require(type(offset) is int and 0<=offset<=0x7fffffffffffffff,'seek offset')
            return os.lseek(self._handle(sid,h),offset,os.SEEK_SET)
    def sync(self,sid,h):
        with self._lock: os.fsync(self._handle(sid,h,WRITE))
    def mkdir(self,sid,path):
        with self._lock:
            root,parts=self._resolve(sid,path,WRITE)
            parent=self._parent(root,parts)
            try: os.mkdir(parts[-1],0o700,dir_fd=parent)
            finally: os.close(parent)
    def close(self,sid,h):
        with self._lock:
            fd=self._handle(sid,h)
            del self._handles[h]
            os.close(fd)
    def close_session(self,sid):
        with self._lock:
            require(type(sid) is int and sid in self._sessions,'session')
            for h in [h for h,e in self._handles.items() if e.owner==sid]:
                self.close(sid,h)
            for fd,_ in self._sessions.pop(sid).values(): os.close(fd)
    def counts(self):
        with self._lock: return len(self._sessions),len(self._handles)
