/* Owned PE, embedded immutable DLL; not a universal dynamic loader. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"
#include "../runtime/dll.h"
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
    int mode;
    if(!strcmp(argv[1],"normal")) mode=0;
    else if(!strcmp(argv[1],"stale")) mode=1;
    else if(!strcmp(argv[1],"policy")) mode=2;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       limit(RLIMIT_FSIZE,4096)||sysconf(_SC_PAGESIZE)!=4096) return 70;
    _Static_assert(DLL_CODE+4096<=sizeof dll_data,"DLL code bound");
    _Static_assert(DLL_EXPORT>=DLL_CODE && DLL_EXPORT<DLL_CODE+4096,"DLL export bound");
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    dll=mmap(NULL,sizeof dll_data,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED||dll==MAP_FAILED) return 70;
    memcpy(root,fixture,sizeof fixture);
    memcpy(dll,dll_data,sizeof dll_data);
    PATCH(LoadLibraryA,load);
    PATCH(GetProcAddress,proc);
    PATCH(FreeLibrary,dll_release);
    if(mprotect(root,sizeof fixture,PROT_READ)||
       mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)||
       mprotect(dll,sizeof dll_data,PROT_NONE)) return 70;
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    if(install_policy((uintptr_t)(dll+DLL_CODE))) return 75;
    if(mode==2) {
        if(toggle(PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(76);
        if(syscall(SYS_mprotect,root+FIX_CODE,4096,PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(77);
        if(syscall(SYS_mprotect,dll+DLL_CODE,8192,PROT_READ|PROT_EXEC)!=-1||errno!=EPERM) _exit(78);
        if(syscall(SYS_getpid)!=-1||errno!=EPERM) _exit(79);
        _exit(0);
    }
    uint64_t result=entry((uint64_t)mode);
    _exit(result==42 && !refs && mode==0?0:73);
}
