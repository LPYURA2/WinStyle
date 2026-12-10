"""Autonomous persistent registry service; scoped settings, not a Windows hive.
Trusted host chooses DB path and session identity. No guest filesystem path."""
import re
import sqlite3
from threading import RLock

REG_SZ,REG_BINARY,REG_DWORD=1,3,4
MAX_DATA=65536
MAX_HANDLES=1024
class RegistryError(ValueError): pass
def check(ok,msg):
    if not ok: raise RegistryError(msg)
def identity(value):
    check(type(value) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',value) is not None,'identity')
    return value
def name(value,*,empty=False):
    check(type(value) is str and (empty or bool(value)) and len(value)<=255,'name')
    check(not any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff or c in '\\/' for c in value),'name characters')
    return value.casefold()
def key_name(value):
    check(type(value) is str and 0<len(value)<=1024,'key length')
    parts=value.split('\\')
    check(len(parts)<=64 and all(p not in ('.','..') for p in parts),'key components')
    return '\\'.join(name(p) for p in parts)
def validate_value(kind,data):
    check(type(kind) is int and kind in (REG_SZ,REG_BINARY,REG_DWORD),'value type')
    check(type(data) is bytes and len(data)<=MAX_DATA,'value bytes')
    if kind==REG_DWORD:check(len(data)==4,'DWORD length')
    if kind==REG_SZ:
        check(len(data)>=2 and len(data)%2==0 and data.endswith(b'\0\0'),'string termination')
        try:text=data.decode('utf-16-le')
        except UnicodeDecodeError as exc:raise RegistryError('UTF-16') from exc
        check(text.endswith('\0') and '\0' not in text[:-1],'string content')

class Registry:
    def __init__(self,path):
        self._lock=RLock();self._next=1;self._sessions={};self._handles={};self._closed=False
        self.db=sqlite3.connect(path,check_same_thread=False)
        try:
            self.db.execute('PRAGMA foreign_keys=ON')
            self.db.execute('PRAGMA synchronous=FULL')
            with self.db:
                self.db.execute('CREATE TABLE IF NOT EXISTS keys (u TEXT NOT NULL,a TEXT NOT NULL,k TEXT NOT NULL,PRIMARY KEY(u,a,k))')
                self.db.execute('CREATE TABLE IF NOT EXISTS vals (u TEXT NOT NULL,a TEXT NOT NULL,k TEXT NOT NULL,n TEXT NOT NULL,t INTEGER NOT NULL,d BLOB NOT NULL,PRIMARY KEY(u,a,k,n),FOREIGN KEY(u,a,k) REFERENCES keys(u,a,k))')
        except BaseException:self.db.close();raise
    def _id(self):
        check(self._next<=0xffffffffffffffff,'id exhaustion')
        i=self._next;self._next+=1;return i
    def session(self,user,app,*,writable=True):
        with self._lock:
            check(not self._closed and len(self._sessions)<64 and type(writable) is bool,'session budget')
            u,a=identity(user),identity(app)
            sid=self._id();self._sessions[sid]=(u,a,writable);return sid
    def _scope(self,sid):
        check(type(sid) is int and sid in self._sessions,'session')
        return self._sessions[sid]
    def open(self,sid,key,*,create=False):
        with self._lock:
            u,a,w=self._scope(sid);k=key_name(key)
            check(type(create) is bool and (not create or w),'create rights')
            check(len(self._handles)<MAX_HANDLES,'handle limit')
            h=self._id()
            with self.db:
                if create:self.db.execute('INSERT OR IGNORE INTO keys VALUES(?,?,?)',(u,a,k))
                check(self.db.execute('SELECT 1 FROM keys WHERE u=? AND a=? AND k=?',(u,a,k)).fetchone() is not None,'key missing')
            self._handles[h]=(sid,u,a,k,w);return h
    def _lookup(self,sid,h,write=False):
        self._scope(sid)
        check(type(h) is int and h in self._handles,'handle')
        owner,u,a,k,w=self._handles[h]
        check(owner==sid and (not write or w),'handle rights')
        return u,a,k
    def set(self,sid,h,n,kind,data):
        with self._lock:
            u,a,k=self._lookup(sid,h,True);n=name(n,empty=True);validate_value(kind,data)
            with self.db:
                self.db.execute('INSERT INTO vals VALUES(?,?,?,?,?,?) ON CONFLICT(u,a,k,n) DO UPDATE SET t=excluded.t,d=excluded.d',(u,a,k,n,kind,data))
    def query(self,sid,h,n):
        with self._lock:
            u,a,k=self._lookup(sid,h);n=name(n,empty=True)
            row=self.db.execute('SELECT t,d FROM vals WHERE u=? AND a=? AND k=? AND n=?',(u,a,k,n)).fetchone()
            check(row is not None,'value missing')
            validate_value(*row);return row
    def delete_value(self,sid,h,n):
        with self._lock:
            u,a,k=self._lookup(sid,h,True);n=name(n,empty=True)
            with self.db:
                check(self.db.execute('DELETE FROM vals WHERE u=? AND a=? AND k=? AND n=?',(u,a,k,n)).rowcount==1,'value missing')
    def close(self,sid,h):
        with self._lock:self._lookup(sid,h);del self._handles[h]
    def close_session(self,sid):
        with self._lock:
            self._scope(sid)
            for h in [h for h,v in self._handles.items() if v[0]==sid]:del self._handles[h]
            del self._sessions[sid]
    def counts(self):
        with self._lock:return len(self._sessions),len(self._handles)
    def shutdown(self):
        with self._lock:
            if not self._closed:
                self._handles.clear();self._sessions.clear();self.db.close();self._closed=True
