/* Fixed owned fixture. All file operations go to a separate broker. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"
#include "../runtime/error.h"
#include "../runtime/wire.h"
#define REQUEST_LIMIT 128u
#define BAD ((void *)UINTPTR_MAX)
enum { OPEN = WS_OP_FILE_OPEN, READ_FILE = WS_OP_FILE_READ, WRITE_FILE = WS_OP_FILE_WRITE, CLOSE_FILE = WS_OP_FILE_CLOSE, SYNC_FILE = WS_OP_FILE_SYNC, SEEK_FILE = WS_OP_FILE_SEEK, DONE = WS_OP_COMPLETE, OPEN_W = WS_OP_FILE_OPEN_W };
static unsigned char *root,*arena;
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
static uint32_t transport(struct packet *q,struct packet *r,uint32_t failure) {
    if(broken||seq>=REQUEST_LIMIT) return failure;
    q->magic=MAGIC;q->version=VERSION;q->seq=++seq;
    memset(r,0,sizeof *r);
    if(transfer(SYS_write,1,q,sizeof *q)||transfer(SYS_read,0,r,sizeof *r)||
       r->magic!=MAGIC||r->version!=VERSION||r->op!=q->op||r->seq!=seq||r->a>65535) {
        broken=1;return failure;
    }
    return (uint32_t)r->a;
}
static int rpc(struct packet *q,struct packet *r) {
    uint32_t status=transport(q,r,31);
    if(status){last_error=status;return 0;}
    return 1;
}

static int range(const void *p,size_t n) {
    uintptr_t x=(uintptr_t)p,b=(uintptr_t)arena;
    return x>=b&&x-b<=4096&&n<=4096-(x-b);
}
static int out_ok(uint32_t *p) {return range(p,4)&&!((uintptr_t)p%4);}
enum { REG_CREATE = WS_OP_REG_CREATE, REG_OPEN = WS_OP_REG_OPEN, REG_SET = WS_OP_REG_SET, REG_QUERY = WS_OP_REG_QUERY, REG_DELETE = WS_OP_REG_DELETE, REG_CLOSE = WS_OP_REG_CLOSE, REG_DONE = WS_OP_REG_COMPLETE };
static uint32_t registry_rpc(struct packet *q,struct packet *r) {
    return transport(q,r,31);
}
#include "../runtime/file_api.h"
#include "../runtime/registry_api.h"
enum { OPEN_AUDIO = WS_OP_AUDIO_OPEN, WRITE_AUDIO = WS_OP_AUDIO_WRITE, RESET_AUDIO = WS_OP_AUDIO_RESET, CLOSE_AUDIO = WS_OP_AUDIO_CLOSE };
static uint32_t audio_rpc(struct packet *q,struct packet *r){return transport(q,r,1);}
#include "../runtime/audio_api.h"
enum { CREATE = WS_OP_GUI_CREATE, SHOW = WS_OP_GUI_SHOW, GETDC = WS_OP_GUI_GETDC, RELEASEDC = WS_OP_GUI_RELEASEDC, PIXEL = WS_OP_GUI_PIXEL, PEEK = WS_OP_GUI_PEEK, DESTROY = WS_OP_GUI_DESTROY, GUI_DONE = WS_OP_GUI_COMPLETE, BLIT = WS_OP_GUI_BLIT, FRAME_BEGIN = WS_OP_GUI_FRAME_BEGIN, FRAME_CHUNK = WS_OP_GUI_FRAME_CHUNK, FRAME_COMMIT = WS_OP_GUI_FRAME_COMMIT, SHARED_PRESENT = WS_OP_GUI_SHARED_PRESENT, SET_TIMER = WS_OP_GUI_SET_TIMER, KILL_TIMER = WS_OP_GUI_KILL_TIMER };
#include "../runtime/gui_api.h"
#define arena memory_arena
#include "../runtime/memory.h"
#undef arena
#include "../runtime/process.h"
enum { GET_PID = WS_OP_GET_PID };
static uint32_t __attribute__((ms_abi,noinline)) get_pid(void) {
    struct packet q={.op=GET_PID},r;
    if(transport(&q,&r,31)||!r.b||r.b>UINT32_MAX)return 0;
    return (uint32_t)r.b;
}
enum { EVENT_CREATE = WS_OP_EVENT_CREATE, EVENT_SET = WS_OP_EVENT_SET, EVENT_RESET = WS_OP_EVENT_RESET, EVENT_WAIT = WS_OP_EVENT_WAIT, EVENT_CLOSE = WS_OP_EVENT_CLOSE };
#define EVENT_TAG (UINT64_C(1)<<63)
static uint64_t event_call(uint32_t op,uint64_t a,uint64_t failure) {
    struct packet q={.op=op,.a=a},r;
    return rpc(&q,&r)?r.b:failure;
}
static void * __attribute__((ms_abi,noinline)) create_event(void *sa,int manual,int initial,const uint16_t *name){
    if(sa||!manual||name){last_error=87;return NULL;}
    return (void *)(uintptr_t)event_call(EVENT_CREATE,initial!=0,0);
}
static int __attribute__((ms_abi,noinline)) set_event(void *h){return event_call(EVENT_SET,(uintptr_t)h,0)==1;}
static int __attribute__((ms_abi,noinline)) reset_event(void *h){return event_call(EVENT_RESET,(uintptr_t)h,0)==1;}
static uint32_t __attribute__((ms_abi,noinline)) wait_event(void *h,uint32_t ms){
    if(ms){last_error=87;return UINT32_MAX;}
    return (uint32_t)event_call(EVENT_WAIT,(uintptr_t)h,UINT32_MAX);
}
static int __attribute__((ms_abi,noinline)) close_resource(void *h){
    if(((uintptr_t)h & EVENT_TAG) && h!=BAD)return event_call(EVENT_CLOSE,(uintptr_t)h,0)==1;
    return close_file(h);
}
#include "../runtime/dll.h"
#include "../ws09f/thread_probe.h"
#include "thread_lifecycle.h"

static uint32_t __attribute__((ms_abi,noinline)) wait_resource(void *handle,uint32_t milliseconds)
{
    return is_thread_handle(handle) ? wait_for_lifecycle_thread(handle,milliseconds) : wait_event(handle,milliseconds);
}
static int __attribute__((ms_abi,noinline)) close_combined_resource(void *handle)
{
    return is_thread_handle(handle) ? close_lifecycle_handle(handle) : close_resource(handle);
}

static int limit(int k,rlim_t v) {struct rlimit r={v,v};return setrlimit(k,&r);}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(root+IAT_##name,&fp,8); } while(0)
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t,void *);
int main(int argc,char **argv) {
    if(argc!=2) return 64;
    unsigned mode;
    if(!strcmp(argv[1],"normal")) mode=0;
    else if(!strcmp(argv[1],"trap")) mode=1;
    else if(!strcmp(argv[1],"policy")) mode=2;
    else if(!strcmp(argv[1],"readonly")) mode=3;
    else if(!strcmp(argv[1],"released")) mode=4;
    else if(!strcmp(argv[1],"stale")) mode=5;
    else if(!strcmp(argv[1],"tls-only")) mode=6;
    else if(!strcmp(argv[1],"lifecycle-only")) mode=7;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       sysconf(_SC_PAGESIZE)!=4096) return 70;
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    arena=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    dll=mmap(NULL,sizeof dll_data,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(dll==MAP_FAILED) return 70;
    memcpy(dll,dll_data,sizeof dll_data);
    if(mprotect(dll,sizeof dll_data,PROT_NONE)) return 70;
    void *reserved=mmap(NULL,2*ARENA,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED||arena==MAP_FAILED||reserved==MAP_FAILED) return 70;
    memory_arena=((uintptr_t)reserved+ARENA-1)&~((uintptr_t)ARENA-1);
    memcpy(root,fixture,sizeof fixture);
    PATCH(CreateFileA,create_file);
    PATCH(CreateFileW,create_file_w);
    PATCH(ReadFile,read_file);
    PATCH(WriteFile,write_file);
    PATCH(CloseHandle,close_combined_resource);
    PATCH(CreateThread,create_lifecycle_thread);
    PATCH(GetExitCodeThread,get_lifecycle_exit_code);
    PATCH(LoadLibraryA,load);
    PATCH(GetProcAddress,proc);
    PATCH(FreeLibrary,dll_release);
    PATCH(CreateEventW,create_event);
    PATCH(SetEvent,set_event);
    PATCH(ResetEvent,reset_event);
    PATCH(WaitForSingleObject,wait_resource);
    PATCH(FlushFileBuffers,sync_file);
    PATCH(SetFilePointerEx,seek_file);
    PATCH(GetLastError,get_last_error);
    PATCH(SetLastError,set_last_error);
    PATCH(GetCurrentProcessId,get_pid);
    PATCH(GetCurrentThreadId,get_thread_id);
    PATCH(TlsAlloc,tls_alloc);
    PATCH(TlsFree,tls_free);
    PATCH(TlsGetValue,tls_get);
    PATCH(TlsSetValue,tls_set);
    PATCH(GetCommandLineW,command_line);
    PATCH(GetModuleHandleW,module_handle);
    PATCH(GetModuleFileNameW,module_filename);
    PATCH(VirtualAlloc,alloc);
    PATCH(VirtualProtect,protect);
    PATCH(VirtualFree,mem_release);
    PATCH(RegCreateKeyExW,create_key);
    PATCH(RegOpenKeyExW,open_existing);
    PATCH(RegSetValueExW,set_value);
    PATCH(RegQueryValueExW,query_value);
    PATCH(RegDeleteValueW,delete_value);
    PATCH(RegCloseKey,close_key);
    PATCH(waveOutOpen,open_audio);
    PATCH(waveOutPrepareHeader,prepare_audio);
    PATCH(waveOutWrite,write_audio);
    PATCH(waveOutUnprepareHeader,unprepare_audio);
    PATCH(waveOutReset,reset_audio);
    PATCH(waveOutClose,close_audio);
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

    if(mprotect(root,sizeof fixture,PROT_READ)||mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    if(prepare_thread_probe()||prepare_lifecycle_workers()) _exit(71);
    if(install_policy(memory_arena,(uintptr_t)(dll+DLL_CODE))) _exit(75);
    if(verify_thread_contexts()) _exit(85);
    if(mode==6) _exit(0);
    if(verify_thread_lifecycle()) _exit(86);
    if(mode==7) _exit(0);
    if(mode==2) {
        if(syscall(SYS_openat,-100,"/dev/null",0)!=-1||errno!=EPERM) _exit(76);
        if(syscall(SYS_mprotect,root+FIX_CODE,4096,PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(77);
        if(change(slot(0),PROT_READ|PROT_EXEC)!=-1||errno!=EPERM) _exit(78);
        if(syscall(SYS_mprotect,slot(0),2*PAGE,PROT_READ)!=-1||errno!=EPERM) _exit(79);
        if(change((void *)(memory_arena+PAGE),PROT_READ)!=-1||errno!=EPERM) _exit(80);
        if(syscall(SYS_getpid)!=-1||errno!=EPERM) _exit(81);
        if(change(slot(0),PROT_READ|PROT_WRITE)||change(slot(0),PROT_NONE)) _exit(82);
        if(toggle(PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(83);
        if(toggle(PROT_READ|PROT_EXEC)||toggle(PROT_NONE)) _exit(84);
        _exit(0);
    }
    uint64_t result=entry(mode,arena);
    if(result!=42) _exit(result>0 && result<64 ? (int)result : 73);
    if(refs) _exit(74);
    for(unsigned i=0;i<SLOTS;i++) if(state[i]) _exit(74);
    struct packet q={.op=DONE,.a=result},r;
    _exit(!broken&&result==42&&rpc(&q,&r)&&r.b==1?0:73);
}
