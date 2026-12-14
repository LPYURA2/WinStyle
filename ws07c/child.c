/* Fixed owned fixture. All file operations go to a separate broker. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"

#include "../runtime/wire.h"
#define BAD ((void *)UINTPTR_MAX)
enum { CREATE = WS_OP_GUI_CREATE, SHOW = WS_OP_GUI_SHOW, GETDC = WS_OP_GUI_GETDC, RELEASEDC = WS_OP_GUI_RELEASEDC, PIXEL = WS_OP_GUI_PIXEL, PEEK = WS_OP_GUI_PEEK, DESTROY = WS_OP_GUI_DESTROY, DONE = WS_OP_GUI_COMPLETE, BLIT = WS_OP_GUI_BLIT, FRAME_BEGIN = WS_OP_GUI_FRAME_BEGIN, FRAME_CHUNK = WS_OP_GUI_FRAME_CHUNK, FRAME_COMMIT = WS_OP_GUI_FRAME_COMMIT, SHARED_PRESENT = WS_OP_GUI_SHARED_PRESENT, SET_TIMER = WS_OP_GUI_SET_TIMER, KILL_TIMER = WS_OP_GUI_KILL_TIMER };
#ifdef WS_FRAME
#define ARENA_SIZE 262144u
#define REQUEST_LIMIT 2048u
#else
#define ARENA_SIZE 4096u
#define REQUEST_LIMIT 64u
#endif
static unsigned char *root,*arena;
#ifdef WS_SHARED
static unsigned char *shared_pixels;
#define SHARED_SIZE 256000u
#endif
static uint32_t seq;
static int broken;
static int transfer(long nr,int fd,void *buf,size_t n) {
    unsigned char *p=buf;
    while(n) {
        long k=syscall(nr,fd,p,n);
        if(k<0&&errno==EINTR) continue;
        if(k<=0||(size_t)k>n) return -1;
        p+=k;n-=(size_t)k;
    }
    return 0;
}
static uint32_t registry_rpc(struct packet *q,struct packet *r) {
    if(broken||seq>=REQUEST_LIMIT) return 31;
    q->magic=MAGIC;q->version=VERSION;q->seq=++seq;
    memset(r,0,sizeof *r);
    if(transfer(SYS_write,1,q,sizeof *q)||transfer(SYS_read,0,r,sizeof *r)||
       r->magic!=MAGIC||r->version!=VERSION||r->op!=q->op||r->seq!=seq||r->a>65535) {
        broken=1;return 31;
    }
    return (uint32_t)r->a;
}
static int range(const void *p,size_t n) {
    uintptr_t x=(uintptr_t)p,b=(uintptr_t)arena;
    return x>=b&&x-b<=ARENA_SIZE&&n<=ARENA_SIZE-(x-b);
}


#include "../runtime/gui_api.h"
static int limit(int k,rlim_t v) {struct rlimit r={v,v};return setrlimit(k,&r);}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(root+IAT_##name,&fp,8); } while(0)
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t,void *);
int main(int argc,char **argv) {
#ifdef WS_SHARED
    if(argc!=3)return 64;
    char *end=NULL;
    long fd=strtol(argv[2],&end,10);
    if(!end||*end||fd<3||fd>2147483647L)return 64;
    struct stat st;
    int seals=fcntl((int)fd,F_GET_SEALS);
    if(fstat((int)fd,&st)||st.st_size!=SHARED_SIZE||seals<0||
       (seals&(F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL))!=(F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL))return 70;
    shared_pixels=mmap(NULL,SHARED_SIZE,PROT_READ|PROT_WRITE,MAP_SHARED,(int)fd,0);
    if(shared_pixels==MAP_FAILED||close((int)fd))return 70;
#else
    if(argc!=2)return 64;
#endif
    unsigned mode;
    if(!strcmp(argv[1],"normal"))mode=0;
    else if(!strcmp(argv[1],"trap"))mode=1;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||sysconf(_SC_PAGESIZE)!=4096)return 70;
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    arena=mmap(NULL,ARENA_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED||arena==MAP_FAILED)return 70;
    memcpy(root,fixture,sizeof fixture);
    PATCH(CreateWindowExW,create_window);
    PATCH(ShowWindow,show_window);
    PATCH(GetDC,get_dc);
    PATCH(ReleaseDC,release_dc);
    PATCH(SetPixel,set_pixel);
#ifdef WS_RASTER
    PATCH(SetDIBitsToDevice,set_dib);
#endif
    PATCH(PeekMessageW,peek_message);
    PATCH(DestroyWindow,destroy_window);
#ifdef WS_CLASSES
    PATCH(RegisterClassW,register_class);
    PATCH(UnregisterClassW,unregister_class);
    PATCH(DispatchMessageW,dispatch_message);
    PATCH(DefWindowProcW,def_window_proc);
    PATCH(PostQuitMessage,post_quit);
#ifdef WS_TIMERS
    PATCH(SetTimer,set_timer);
    PATCH(KillTimer,kill_timer);
#endif
#endif
    if(mprotect(root,sizeof fixture,PROT_READ)||mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC))return 70;
    if(install_policy())return 75;
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    uint64_t result=entry(mode,arena);
    struct packet q={.op=DONE,.a=result},r;
    _exit(!broken&&result==42&&!registry_rpc(&q,&r)&&r.b==1?0:73);
}
