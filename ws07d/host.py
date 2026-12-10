"""Trusted Linux test-host presenter using Tk/X11, not a guest API.
Only the broker calls this adapter. No guest access to DISPLAY or X sockets."""
import tkinter as tk
from wswindows import WM_LBUTTONDOWN,WM_LBUTTONUP,WM_MOUSEMOVE,WindowError
from ws07c import broker as gui

def rgb_bytes(pixels):
    if type(pixels) is not bytes or len(pixels)%4:raise ValueError('BGRA buffer')
    out=bytearray(len(pixels)//4*3)
    out[0::3]=pixels[2::4]
    out[1::3]=pixels[1::4]
    out[2::3]=pixels[0::4]
    return bytes(out)

class Presenter:
    def __init__(self,service,*,scale=8):
        if type(scale) is not int or not 1<=scale<=16:raise ValueError('scale')
        self.service=service;self.scale=scale;self.root=tk.Tk();self.root.withdraw()
        self.views={};self.closed=False
    def pump(self):
        self.root.update_idletasks();self.root.update()
    def _safe(self,fn,*args):
        try:fn(*args)
        except WindowError:pass # stale, unfocused, or saturated input queue
    def _key(self,h,event,pressed):
        # Restricted ASCII letters, digits and common control keys.
        key=event.keysym
        vk={'Return':13,'Escape':27,'BackSpace':8,'Tab':9,'space':32,
            'Left':37,'Up':38,'Right':39,'Down':40}.get(key)
        if vk is None and len(key)==1 and key.isascii() and key.isalnum():vk=ord(key.upper())
        if vk is not None:self._safe(self.service.host_key,h,vk,pressed)
    def _mouse(self,h,event,code):
        self._safe(self.service.host_mouse,h,event.x//self.scale,event.y//self.scale,code)
    def attach(self,h):
        if h in self.views:return
        w,y,p=self.service.host_snapshot(h)
        # Limit the *test* presenter's scaled image allocation.
        if w*self.scale>4096 or y*self.scale>4096:raise ValueError('presenter size')
        top=tk.Toplevel(self.root);top.withdraw()
        try:
            top.title('WinStyle')
            canvas=tk.Canvas(top,width=w*self.scale,height=y*self.scale,borderwidth=0,highlightthickness=0)
            canvas.pack()
            item=canvas.create_image(0,0,anchor='nw')
            self.views[h]=[top,canvas,item,None]
            canvas.bind('<FocusIn>',lambda e:self._safe(self.service.host_focus,h))
            canvas.bind('<KeyPress>',lambda e:self._key(h,e,True))
            canvas.bind('<KeyRelease>',lambda e:self._key(h,e,False))
            canvas.bind('<ButtonPress-1>',lambda e:self._mouse(h,e,WM_LBUTTONDOWN))
            canvas.bind('<ButtonRelease-1>',lambda e:self._mouse(h,e,WM_LBUTTONUP))
            canvas.bind('<Motion>',lambda e:self._mouse(h,e,WM_MOUSEMOVE))
            top.protocol('WM_DELETE_WINDOW',lambda:self._safe(self.service.host_close,h))
            self.present(h)
        except BaseException:
            self.views.pop(h,None);top.destroy();raise
    def present(self,h):
        top,canvas,item,_=self.views[h]
        w,y,p=self.service.host_snapshot(h)
        if w*self.scale>4096 or y*self.scale>4096:raise ValueError('presenter size')
        raw=f'P6\n{w} {y}\n255\n'.encode('ascii')+rgb_bytes(p)
        photo=tk.PhotoImage(master=self.root,data=raw,format='PPM')
        if self.scale!=1:photo=photo.zoom(self.scale,self.scale)
        canvas.configure(width=w*self.scale,height=y*self.scale)
        canvas.itemconfigure(item,image=photo);self.views[h][3]=photo
        self.pump()
    def show(self,h,visible):
        if visible:
            self.attach(h);top,canvas,_,_=self.views[h]
            top.deiconify();self.pump();canvas.focus_force();self.pump()
        elif h in self.views:
            self.views[h][0].withdraw();self.pump()
    def detach(self,h):
        view=self.views.pop(h,None)
        if view is not None:view[0].destroy();self.pump()
    def detach_all(self):
        for h in list(self.views):self.detach(h)
    def close(self):
        if not self.closed:
            self.detach_all();self.root.destroy();self.closed=True
    def after_request(self,session,op,a,b):
        if op==gui.SHOW:self.show(a//2,b==5)
        elif op in (gui.PIXEL,gui.BLIT,gui.FRAME_COMMIT,gui.SHARED_PRESENT):
            h=session.dcs.get(a)
            if h in self.views:self.present(h)
        elif op==gui.DESTROY:self.detach(a//2)
        else:self.pump()
