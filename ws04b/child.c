/* Fixed owned PE and a small preallocated data arena. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"
#include "../runtime/memory.h"
static int limit(int kind,rlim_t v) {
    struct rlimit r={v,v};return setrlimit(kind,&r);
}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(p+IAT_##name,&fp,8); } while(0)
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t);
int main(int argc,char **argv) {
    if(argc!=2) return 64;
    int mode;
    if(!strcmp(argv[1],"normal")) mode=0;
    else if(!strcmp(argv[1],"readonly")) mode=1;
    else if(!strcmp(argv[1],"released")) mode=2;
    else if(!strcmp(argv[1],"policy")) mode=3;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       limit(RLIMIT_FSIZE,4096)||sysconf(_SC_PAGESIZE)!=PAGE) return 70;
    _Static_assert(FIX_ENTRY>=FIX_CODE && FIX_ENTRY<FIX_CODE+FIX_CODE_SIZE,"entry");
    _Static_assert(FIX_CODE+FIX_CODE_SIZE<=sizeof fixture,"code");
    unsigned char *p=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED) return 70;
    memcpy(p,fixture,sizeof fixture);
    PATCH(VirtualAlloc,alloc);
    PATCH(VirtualFree,mem_release);
    PATCH(VirtualProtect,protect);
    if(mprotect(p,sizeof fixture,PROT_READ)||mprotect(p+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    void *reserved=mmap(NULL,2*ARENA,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(reserved==MAP_FAILED) return 70;
    arena=((uintptr_t)reserved+ARENA-1)&~((uintptr_t)ARENA-1);
    entry_fn entry=(entry_fn)(p+FIX_ENTRY);
    if(install_policy(arena)) return 75;
    if(mode==3) {
        if(change(p+FIX_CODE,PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) return 76;
        if(change(slot(0),PROT_READ|PROT_EXEC)!=-1||errno!=EPERM) return 77;
        if(syscall(SYS_mprotect,slot(0),2*PAGE,PROT_READ)!=-1||errno!=EPERM) return 78;
        if(change((void *)(arena+PAGE),PROT_READ)!=-1||errno!=EPERM) return 79;
        if(syscall(SYS_getpid)!=-1||errno!=EPERM) return 80;
        if(change(slot(0),PROT_READ|PROT_WRITE)||change(slot(0),PROT_NONE)) return 81;
        _exit(0);
    }
    uint64_t result=entry((uint64_t)mode);
    if(result!=42||mode) return 73;
    for(unsigned i=0;i<SLOTS;i++) if(state[i]) return 74;
    _exit(0);
}
