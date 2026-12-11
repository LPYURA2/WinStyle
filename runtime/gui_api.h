/* Shared restricted GUI implementations. */
static int copy_wide(unsigned char *dst,const uint16_t *s,size_t cap) {
    uintptr_t x=(uintptr_t)s,b=(uintptr_t)root;
    if(x<b||x-b>=sizeof fixture||x%2)return 0;
    for(size_t i=0;i+2<=cap&&i+2<=sizeof fixture-(x-b);i+=2) {
        uint16_t c;memcpy(&c,(const unsigned char *)s+i,2);
        dst[i]=(unsigned char)c;dst[i+1]=(unsigned char)(c>>8);
        if(!c)return i>0;
    }
    return 0;
}
#ifdef WS_CLASSES
typedef int64_t (__attribute__((ms_abi)) *wndproc)(void *,uint32_t,uint64_t,int64_t);
struct wndclass {uint32_t style,pad;wndproc proc;int32_t cls_extra,wnd_extra;void *instance,*icon,*cursor,*brush,*menu;const uint16_t *name;};
_Static_assert(sizeof(struct wndclass)==72,"WNDCLASSW");
static unsigned char registered_name[32];
static wndproc registered_proc;
static void *class_hwnd;
static int quit_pending;
static int32_t quit_code;
static uint16_t __attribute__((ms_abi,noinline)) register_class(const struct wndclass *wc) {
    unsigned char name[32]={0};
    if(registered_proc||!range(wc,sizeof *wc)||(uintptr_t)wc%8||
       wc->style||wc->cls_extra||wc->wnd_extra||wc->instance||wc->icon||wc->cursor||wc->brush||wc->menu||
       (uintptr_t)wc->proc!=(uintptr_t)(root+FIX_CALLBACK)||!copy_wide(name,wc->name,sizeof name))return 0;
    memcpy(registered_name,name,sizeof name);registered_proc=wc->proc;return 1;
}
static int __attribute__((ms_abi,noinline)) unregister_class(const uint16_t *name,void *instance) {
    unsigned char local[32]={0};
    if(instance||class_hwnd||!registered_proc||!copy_wide(local,name,sizeof local)||memcmp(local,registered_name,sizeof local))return 0;
    registered_proc=NULL;memset(registered_name,0,sizeof registered_name);return 1;
}
static void __attribute__((ms_abi,noinline)) post_quit(int code) {quit_pending=1;quit_code=code;}
#endif
static void * __attribute__((ms_abi,noinline)) create_window(uint32_t ex,const uint16_t *cls,const uint16_t *title,uint32_t style,int x,int y,int w,int h,void *parent,void *menu,void *instance,void *param) {
#ifdef WS_CLASSES
    if(!registered_proc||class_hwnd)return NULL;
    const unsigned char *expected=registered_name;
#else
    static const unsigned char expected[]={83,0,84,0,65,0,84,0,73,0,67,0,0,0};
#endif
    unsigned char name[32]={0};
    struct packet q={.op=CREATE,.a=(uint32_t)w,.b=(uint32_t)h},r;
    if(ex||style||x||y||parent||menu||instance||param||w<=0||h<=0||
       !copy_wide(name,cls,sizeof name)||
#ifdef WS_CLASSES
       memcmp(name,expected,sizeof name)||
#else
       memcmp(name,expected,sizeof expected)||
#endif
       !copy_wide(q.data,title,CAP))return NULL;
    if(registry_rpc(&q,&r)||!r.b)return NULL;
    void *handle=(void *)(uintptr_t)r.b;
#ifdef WS_CLASSES
    class_hwnd=handle;
    (void)registered_proc(handle,1,0,0);
#endif
    return handle;
}
static int __attribute__((ms_abi,noinline)) show_window(void *h,int cmd) {
    struct packet q={.op=SHOW,.a=(uintptr_t)h,.b=(uint32_t)cmd},r;
    if(cmd!=0&&cmd!=5)return 0;
    return registry_rpc(&q,&r)?0:(int)r.b;
}
static void * __attribute__((ms_abi,noinline)) get_dc(void *h) {
    struct packet q={.op=GETDC,.a=(uintptr_t)h},r;
    return registry_rpc(&q,&r)?NULL:(void *)(uintptr_t)r.b;
}
static int __attribute__((ms_abi,noinline)) release_dc(void *h,void *dc) {
    struct packet q={.op=RELEASEDC,.a=(uintptr_t)h,.b=(uintptr_t)dc},r;
    return registry_rpc(&q,&r)?0:(int)r.b;
}
static uint32_t __attribute__((ms_abi,noinline)) set_pixel(void *dc,int x,int y,uint32_t color) {
    struct packet q={.op=PIXEL,.a=(uintptr_t)dc,.b=color},r;
    if(x<0||y<0||color>0xffffff)return UINT32_MAX;
    uint32_t xy[2]={(uint32_t)x,(uint32_t)y};
    memcpy(q.data,xy,sizeof xy);
    return registry_rpc(&q,&r)?UINT32_MAX:(uint32_t)r.b;
}
struct msg {uint64_t hwnd;uint32_t message,pad;uint64_t wparam,lparam;uint32_t time;int32_t x,y;uint32_t reserved;};
_Static_assert(sizeof(struct msg)==48,"MSG");
#ifdef WS_CLASSES
static struct msg last_message;
static int dispatchable;
#endif
static int __attribute__((ms_abi,noinline)) peek_message(struct msg *m,void *h,uint32_t min,uint32_t max,uint32_t remove) {
    struct packet q={.op=PEEK,.b=remove==0},r;
    if(h||min||max||remove>1||!range(m,sizeof *m)||(uintptr_t)m%8)return 0;
    if(registry_rpc(&q,&r))return 0;
    if(r.b!=1) {
#ifdef WS_CLASSES
        if(quit_pending) {
            memset(m,0,sizeof *m);m->message=18;m->wparam=(uint64_t)(uint32_t)quit_code;
            if(remove){quit_pending=0;dispatchable=0;}
            return 1;
        }
#endif
        return 0;
    }
    memcpy(m,r.data,sizeof *m);
#ifdef WS_CLASSES
    if(remove){last_message=*m;dispatchable=1;}
#endif
    return 1;
}
static int __attribute__((ms_abi,noinline)) destroy_window(void *h) {
    struct packet q={.op=DESTROY,.a=(uintptr_t)h},r;
    if(registry_rpc(&q,&r)||r.b!=1)return 0;
#ifdef WS_CLASSES
    if(h==class_hwnd){
        class_hwnd=NULL;dispatchable=0;
        if(registered_proc)(void)registered_proc(h,2,0,0);
    }
#endif
    return 1;
}
#ifdef WS_CLASSES
static int64_t __attribute__((ms_abi,noinline)) dispatch_message(const struct msg *m) {
    if(!range(m,sizeof *m)||(uintptr_t)m%8||!dispatchable||
       memcmp(m,&last_message,sizeof *m)||!registered_proc||
       !class_hwnd||m->hwnd!=(uintptr_t)class_hwnd)return 0;
    struct msg copy=*m;dispatchable=0;
    return registered_proc((void *)(uintptr_t)copy.hwnd,copy.message,copy.wparam,(int64_t)copy.lparam);
}
static int64_t __attribute__((ms_abi,noinline)) def_window_proc(void *h,uint32_t code,uint64_t wp,int64_t lp) {
    (void)wp;(void)lp;
    if(code==16&&h==class_hwnd&&h)(void)destroy_window(h);
    return 0;
}
#endif
#ifdef WS_RASTER
struct bitmap_info {uint32_t size;int32_t width,height;uint16_t planes,bits;uint32_t compression,image_size;int32_t xppm,yppm;uint32_t used,important;};
_Static_assert(sizeof(struct bitmap_info)==40,"BITMAPINFOHEADER");
static int __attribute__((ms_abi,noinline)) set_dib(void *dc,int x,int y,uint32_t width,uint32_t height,int sx,int sy,uint32_t start,uint32_t lines,const void *bits,const struct bitmap_info *info,uint32_t usage) {
    if(!range(info,sizeof *info)||(uintptr_t)info%4||sx||sy||start||usage||lines!=height||
       !width||!height||
#ifdef WS_FRAME
       width>320||height>200||
#else
       width>60||height>60||width*height>60||
#endif
       info->size!=40||info->width!=(int32_t)width||info->height!=-(int32_t)height||
       info->planes!=1||info->bits!=32||info->compression||info->used||info->important||
       (info->image_size&&info->image_size!=width*height*4)||!range(bits,width*height*4))return 0;
#ifdef WS_FRAME
    if(width*height>60) {
#ifdef WS_SHARED
        struct packet q={.op=SHARED_PRESENT,.a=(uintptr_t)dc},r;
        uint32_t header[4]={(uint32_t)x,(uint32_t)y,width,height};
        memcpy(shared_pixels,bits,(size_t)width*height*4);
        memcpy(q.data,header,16);
        return registry_rpc(&q,&r)?0:(int)r.b;
#else
        struct packet q={.op=FRAME_BEGIN,.a=(uintptr_t)dc},r;
        uint32_t header[4]={(uint32_t)x,(uint32_t)y,width,height};
        memcpy(q.data,header,16);
        if(registry_rpc(&q,&r))return 0;
        size_t total=(size_t)width*height*4;
        for(size_t offset=0;offset<total;offset+=CAP) {
            struct packet chunk={.op=FRAME_CHUNK,.a=(uintptr_t)dc,.b=offset};
            size_t count=total-offset<CAP?total-offset:CAP;
            memcpy(chunk.data,(const unsigned char *)bits+offset,count);
            if(registry_rpc(&chunk,&r))return 0;
        }
        struct packet end={.op=FRAME_COMMIT,.a=(uintptr_t)dc};
        return registry_rpc(&end,&r)?0:(int)r.b;
#endif
    }
#endif
    struct packet q={.op=BLIT,.a=(uintptr_t)dc},r;
    uint32_t header[4]={(uint32_t)x,(uint32_t)y,width,height};
    memcpy(q.data,header,16);memcpy(q.data+16,bits,width*height*4);
    return registry_rpc(&q,&r)?0:(int)r.b;
}
#endif
#ifdef WS_TIMERS
static uint64_t __attribute__((ms_abi,noinline)) set_timer(void *h,uint64_t ident,uint32_t interval,void *callback) {
    struct packet q={.op=SET_TIMER,.a=(uintptr_t)h,.b=ident},r;
    if(callback||!ident)return 0;
    memcpy(q.data,&interval,4);
    return registry_rpc(&q,&r)?0:r.b;
}
static int __attribute__((ms_abi,noinline)) kill_timer(void *h,uint64_t ident) {
    struct packet q={.op=KILL_TIMER,.a=(uintptr_t)h,.b=ident},r;
    return !registry_rpc(&q,&r)&&r.b==1;
}
#endif
