"""Autonomous headless window service. Trusted host controls input/focus.
Real CPU pixel surfaces, no host desktop, no Win32 ABI yet."""
from collections import deque
from dataclasses import dataclass,field
from threading import RLock
import struct
import time
MAX_SIDE=4096
MAX_BYTES=64*1024*1024
MAX_WINDOWS=256
MAX_MESSAGES=256
WM_SIZE=5
WM_SETFOCUS=7
WM_KILLFOCUS=8
WM_PAINT=15
WM_CLOSE=16
WM_KEYDOWN=256
WM_KEYUP=257
WM_TIMER=275
MAX_TIMERS=1024
WM_MOUSEMOVE=512
WM_LBUTTONDOWN=513
WM_LBUTTONUP=514
class WindowError(ValueError):pass
def check(ok,msg):
    if not ok:raise WindowError(msg)
def integer(x,lo,hi):
    return type(x) is int and lo<=x<=hi
def dimensions(w,h):
    check(integer(w,1,MAX_SIDE) and integer(h,1,MAX_SIDE),'dimensions')
    return w*h*4
@dataclass(frozen=True)
class Message:
    hwnd:int
    code:int
    wparam:int=0
    lparam:int=0
@dataclass
class _Window:
    owner:int
    title:str
    width:int
    height:int
    pixels:bytearray
    visible:bool=False
    dirty:bool=False
@dataclass
class _Session:
    queue:deque=field(default_factory=deque)

class WindowService:
    def __init__(self,*,clock=time.monotonic_ns):
        self._clock=clock;self._timers={}
        self._lock=RLock();self._next=1;self._sessions={};self._windows={};self._bytes=0;self._focus=None
    def _id(self):
        check(self._next<=0xffffffffffffffff,'id exhaustion')
        i=self._next;self._next+=1;return i
    def session(self):
        with self._lock:
            check(len(self._sessions)<64,'session budget')
            s=self._id();self._sessions[s]=_Session();return s
    def _session(self,s):
        check(type(s) is int and s in self._sessions,'session')
        return self._sessions[s]
    def _window(self,s,h):
        self._session(s)
        check(type(h) is int and h in self._windows and self._windows[h].owner==s,'window ownership')
        return self._windows[h]
    def _host_window(self,h):
        check(type(h) is int and h in self._windows,'window')
        return self._windows[h]
    def _enqueue(self,s,m):
        q=self._session(s).queue
        check(len(q)<MAX_MESSAGES,'message budget')
        q.append(m)
    def create(self,s,title,w,h):
        with self._lock:
            self._session(s)
            check(type(title) is str and len(title)<=512 and not any(ord(c)<32 or 0xd800<=ord(c)<=0xdfff for c in title),'title')
            n=dimensions(w,h)
            check(len(self._windows)<MAX_WINDOWS and self._bytes+n<=MAX_BYTES,'surface budget')
            pix=bytearray(n);handle=self._id()
            self._windows[handle]=_Window(s,title,w,h,pix);self._bytes+=n
            return handle
    def show(self,s,h,visible=True):
        with self._lock:
            w=self._window(s,h);check(type(visible) is bool,'visibility')
            if not visible and self._focus==h:
                self._enqueue(s,Message(h,WM_KILLFOCUS));self._focus=None
            w.visible=visible
    def invalidate(self,s,h):
        with self._lock:
            w=self._window(s,h)
            if not w.dirty:
                self._enqueue(s,Message(h,WM_PAINT));w.dirty=True
    def fill(self,s,h,x,y,width,height,color):
        """Fill a clipped rectangle with opaque 0xRRGGBB, BGRA8 storage."""
        with self._lock:
            w=self._window(s,h)
            check(all(integer(v,-0x7fffffff,0x7fffffff) for v in (x,y,width,height)) and width>=0 and height>=0,'rectangle')
            check(integer(color,0,0xffffff),'color')
            left=max(0,x);top=max(0,y);right=min(w.width,x+width);bottom=min(w.height,y+height)
            if left>=right or top>=bottom:return
            row=struct.pack('<I',color|0xff000000)*(right-left)
            for yy in range(top,bottom):
                off=(yy*w.width+left)*4
                w.pixels[off:off+len(row)]=row
    def size(self,s,h):
        with self._lock:
            w=self._window(s,h);return w.width,w.height
    def blit(self,s,h,x,y,width,height,data):
        """Top-down BGRX8 block, clipped and copied with opaque alpha."""
        with self._lock:
            w=self._window(s,h)
            n=dimensions(width,height)
            check(integer(x,-0x7fffffff,0x7fffffff) and integer(y,-0x7fffffff,0x7fffffff),'origin')
            check(type(data) is bytes and len(data)==n,'bitmap length')
            left=max(0,x);top=max(0,y);right=min(w.width,x+width);bottom=min(w.height,y+height)
            if left>=right or top>=bottom:return
            for yy in range(top,bottom):
                start=((yy-y)*width+left-x)*4
                row=bytearray(data[start:start+(right-left)*4])
                row[3::4]=b'\xff'*(right-left)
                off=(yy*w.width+left)*4
                w.pixels[off:off+len(row)]=row
    def resize(self,s,h,width,height):
        with self._lock:
            w=self._window(s,h);n=dimensions(width,height);old=len(w.pixels)
            check(self._bytes-old+n<=MAX_BYTES,'surface budget')
            if (width,height)==(w.width,w.height):return
            q=self._session(s).queue
            check(len(q)+(1 if w.dirty else 2)<=MAX_MESSAGES,'message budget')
            pixels=bytearray(n);row=min(width,w.width)*4
            for y in range(min(height,w.height)):
                pixels[y*width*4:y*width*4+row]=w.pixels[y*w.width*4:y*w.width*4+row]
            w.pixels=pixels;w.width=width;w.height=height;self._bytes+=n-old
            self._enqueue(s,Message(h,WM_SIZE,0,width|(height<<16)))
            self.invalidate(s,h)
    def set_timer(self,s,h,ident,interval):
        with self._lock:
            self._window(s,h)
            check(integer(ident,1,0x7fffffffffffffff) and integer(interval,0,0x7fffffff),'timer arguments')
            key=(h,ident)
            check(key in self._timers or len(self._timers)<MAX_TIMERS,'timer budget')
            period=max(10,interval)*1000000
            self._timers[key]=(period,self._clock()+period)
            return ident
    def kill_timer(self,s,h,ident):
        with self._lock:
            self._window(s,h)
            check(integer(ident,1,0x7fffffffffffffff),'timer id')
            return self._timers.pop((h,ident),None) is not None
    def _timer_message(self,s,remove):
        now=self._clock()
        due=[(deadline,h,ident,period) for (h,ident),(period,deadline) in self._timers.items()
             if self._windows[h].owner==s and deadline<=now]
        if not due:return None
        deadline,h,ident,period=min(due)
        if remove:
            self._timers[h,ident]=(period,deadline+((now-deadline)//period+1)*period)
        return Message(h,WM_TIMER,ident,0)
    def timer_count(self):
        with self._lock:return len(self._timers)
    def next_message(self,s,*,remove=True):
        with self._lock:
            q=self._session(s).queue
            check(type(remove) is bool,'remove flag')
            if not q:return self._timer_message(s,remove)
            if not remove:return q[0]
            m=q.popleft()
            if m.code==WM_PAINT:self._window(s,m.hwnd).dirty=False
            return m
    def host_focus(self,h):
        """Only trusted host may call this entry point."""
        with self._lock:
            w=self._host_window(h);check(w.visible,'hidden window')
            if self._focus==h:return
            old=self._windows.get(self._focus)
            needed={w.owner:1}
            if old:needed[old.owner]=needed.get(old.owner,0)+1
            for s,n in needed.items():check(len(self._session(s).queue)+n<=MAX_MESSAGES,'message budget')
            if old:self._enqueue(old.owner,Message(self._focus,WM_KILLFOCUS))
            self._enqueue(w.owner,Message(h,WM_SETFOCUS));self._focus=h
    def host_key(self,h,key,pressed):
        with self._lock:
            w=self._host_window(h)
            check(w.visible and self._focus==h and integer(key,0,255) and type(pressed) is bool,'key target')
            self._enqueue(w.owner,Message(h,WM_KEYDOWN if pressed else WM_KEYUP,key))
    def host_mouse(self,h,x,y,code):
        with self._lock:
            w=self._host_window(h)
            check(w.visible and self._focus==h and integer(x,0,w.width-1) and integer(y,0,w.height-1),'mouse target')
            check(type(code) is int and code in (WM_MOUSEMOVE,WM_LBUTTONDOWN,WM_LBUTTONUP),'mouse code')
            self._enqueue(w.owner,Message(h,code,0,x|(y<<16)))
    def host_close(self,h):
        with self._lock:
            w=self._host_window(h);self._enqueue(w.owner,Message(h,WM_CLOSE))
    def host_snapshot(self,h):
        with self._lock:
            w=self._host_window(h)
            return w.width,w.height,bytes(w.pixels)
    def destroy(self,s,h):
        with self._lock:
            w=self._window(s,h);self._bytes-=len(w.pixels);del self._windows[h]
            if self._focus==h:self._focus=None
            for key in [key for key in self._timers if key[0]==h]:del self._timers[key]
            ss=self._session(s);ss.queue=deque(m for m in ss.queue if m.hwnd!=h)
    def close_session(self,s):
        with self._lock:
            self._session(s)
            for h in [h for h,w in self._windows.items() if w.owner==s]:self.destroy(s,h)
            del self._sessions[s]
    def counts(self):
        with self._lock:return len(self._sessions),len(self._windows),self._bytes
