/* Fixed owned fixture; no arbitrary executable input. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"

#include "../runtime/events.h"
static int limit(int kind,rlim_t v) {
    struct rlimit r={v,v};return setrlimit(kind,&r);
}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(p+IAT_##name,&fp,8); } while(0)
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(void);
int main(void) {
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       limit(RLIMIT_FSIZE,4096)||sysconf(_SC_PAGESIZE)!=4096) return 70;
    _Static_assert(FIX_ENTRY>=FIX_CODE && FIX_ENTRY<FIX_CODE+FIX_CODE_SIZE,"entry");
    _Static_assert(FIX_CODE+FIX_CODE_SIZE<=sizeof fixture,"code");
    unsigned char *p=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED) return 70;
    memcpy(p,fixture,sizeof fixture);
    PATCH(CreateEventW,create);
    PATCH(SetEvent,set);
    PATCH(ResetEvent,reset);
    PATCH(WaitForSingleObject,wait0);
    PATCH(CloseHandle,close_handle);
    if(mprotect(p,sizeof fixture,PROT_READ)||
       mprotect(p+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    entry_fn entry=(entry_fn)(p+FIX_ENTRY);
    if(install_policy()) return 75;
    uint64_t result=entry(),ack=0;
    if(broken || result!=42 || rpc(DONE,result,0,&ack) || ack!=1) return 73;
    _exit(0);
}
