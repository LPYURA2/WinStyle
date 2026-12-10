/* Unified trusted fixture runtime, using the same API modules as prior probes. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"
#include "../runtime/memory.h"
#include "../runtime/dll.h"
#include "../runtime/events.h"

#ifdef WS_PROCESS_CONTEXT
#include "../runtime/process.h"
#endif

#define GET_PID 7u
static uint32_t __attribute__((ms_abi,noinline)) get_pid(void) {
    uint64_t value=0;
    if(rpc(GET_PID,0,0,&value)||!value||value>UINT32_MAX) return 0;
    return (uint32_t)value;
}
static int limit(int kind,rlim_t v) {
    struct rlimit r={v,v};return setrlimit(kind,&r);
}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(root+IAT_##name,&fp,8); } while(0)
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t);
int main(int argc,char **argv) {
    if(argc!=2) return 64;
    unsigned mode;
    if(!strcmp(argv[1],"normal")) mode=0;
    else if(!strcmp(argv[1],"trap")) mode=1;
    else if(!strcmp(argv[1],"readonly")) mode=2;
    else if(!strcmp(argv[1],"stale")) mode=3;
    else if(!strcmp(argv[1],"policy")) mode=4;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       limit(RLIMIT_FSIZE,4096)||sysconf(_SC_PAGESIZE)!=4096) return 70;
    _Static_assert(FIX_ENTRY>=FIX_CODE && FIX_ENTRY<FIX_CODE+FIX_CODE_SIZE,"entry");
    _Static_assert(FIX_CODE+FIX_CODE_SIZE<=sizeof fixture,"code");
    _Static_assert(DLL_CODE+4096<=sizeof dll_data,"DLL code bound");
    _Static_assert(DLL_EXPORT>=DLL_CODE && DLL_EXPORT<DLL_CODE+4096,"DLL export bound");
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    dll=mmap(NULL,sizeof dll_data,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    void *reserved=mmap(NULL,2*ARENA,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED||dll==MAP_FAILED||reserved==MAP_FAILED) return 70;
    arena=((uintptr_t)reserved+ARENA-1)&~((uintptr_t)ARENA-1);
    memcpy(root,fixture,sizeof fixture);
    memcpy(dll,dll_data,sizeof dll_data);
#ifdef WS_PROCESS_CONTEXT
    PATCH(GetCommandLineW,command_line);
    PATCH(GetModuleHandleW,module_handle);
    PATCH(GetModuleFileNameW,module_filename);
    PATCH(GetLastError,get_last_error);
    PATCH(SetLastError,set_last_error);
#endif
    PATCH(GetCurrentProcessId,get_pid);
    PATCH(CreateEventW,create);
    PATCH(SetEvent,set);
    PATCH(ResetEvent,reset);
    PATCH(WaitForSingleObject,wait0);
    PATCH(CloseHandle,close_handle);
    PATCH(VirtualAlloc,alloc);
    PATCH(VirtualFree,mem_release);
    PATCH(VirtualProtect,protect);
    PATCH(LoadLibraryA,load);
    PATCH(GetProcAddress,proc);
    PATCH(FreeLibrary,dll_release);
    if(mprotect(root,sizeof fixture,PROT_READ)||
       mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)||
       mprotect(dll,sizeof dll_data,PROT_NONE)) return 70;
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    if(install_policy(arena,(uintptr_t)(dll+DLL_CODE))) return 75;
    if(mode==4) {
        if(change(slot(0),PROT_READ|PROT_EXEC)!=-1||errno!=EPERM) _exit(76);
        if(toggle(PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(77);
        if(change(root+FIX_CODE,PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(78);
        if(syscall(SYS_getpid)!=-1||errno!=EPERM) _exit(79);
        if(syscall(SYS_write,2,"",0)!=-1||errno!=EPERM) _exit(80);
        if(syscall(SYS_read,1,root,0)!=-1||errno!=EPERM) _exit(83);
        if(syscall(SYS_mmap,NULL,4096,PROT_READ,MAP_PRIVATE|MAP_ANONYMOUS,-1,0)!=-1||errno!=EPERM) _exit(84);
        if(change(slot(0),PROT_READ|PROT_WRITE)||change(slot(0),PROT_NONE)) _exit(81);
        if(toggle(PROT_READ|PROT_EXEC)||toggle(PROT_NONE)) _exit(82);
        _exit(0);
    }
    uint64_t result=entry(mode),ack=0;
    if(broken||result!=42||refs||mode) return 73;
    for(unsigned i=0;i<SLOTS;i++) if(state[i]) return 74;
    if(rpc(DONE,result,0,&ack)||ack!=1) return 73;
    _exit(0);
}
