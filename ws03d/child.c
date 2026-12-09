/* Fixed owned fixture and two pipes. No external PE or arbitrary commands. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"

#define MAGIC 0x31505357u
#define VERSION 1u
#define GET_PID 1u

typedef uint32_t (__attribute__((ms_abi)) *api_fn)(void);
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t);
struct frame { uint32_t magic, version, value; };
_Static_assert(sizeof(struct frame)==12,"wire frame size");
static unsigned calls;
static uint32_t supplied_pid;

static int transfer(long nr, int fd, void *data, size_t size) {
    unsigned char *p=data;
    while(size) {
        long n=syscall(nr,fd,p,size);
        if(n<0 && errno==EINTR) continue;
        if(n<=0 || (size_t)n>size) return -1;
        p+=n; size-=(size_t)n;
    }
    return 0;
}

static uint32_t __attribute__((ms_abi,noinline)) ws_GetCurrentProcessId(void) {
    if(++calls!=1) return 0;
    struct frame request={MAGIC,VERSION,GET_PID}, response={0,0,0};
    if(transfer(SYS_write,1,&request,sizeof request) ||
       transfer(SYS_read,0,&response,sizeof response)) return 0;
    if(response.magic!=MAGIC || response.version!=VERSION ||
       !response.value || response.value>UINT32_MAX-7) return 0;
    supplied_pid=response.value;
    return supplied_pid;
}
static int limit(int kind, rlim_t value) {
    struct rlimit r={value,value}; return setrlimit(kind,&r);
}
int main(void) {
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||
       limit(RLIMIT_AS,128u*1024u*1024u)||limit(RLIMIT_FSIZE,4096)) return 70;
    if(sysconf(_SC_PAGESIZE)!=4096) return 70;
    _Static_assert(sizeof(api_fn)==8,"x64 pointer");
    _Static_assert(FIX_IAT+8<=sizeof fixture,"IAT bound");
    _Static_assert(FIX_ENTRY>=FIX_CODE && FIX_ENTRY<FIX_CODE+FIX_CODE_SIZE,"entry bound");
    _Static_assert(FIX_CODE+FIX_CODE_SIZE<=sizeof fixture,"code bound");
    unsigned char *p=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,
                          MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED) return 70;
    memcpy(p,fixture,sizeof fixture);
    api_fn api=ws_GetCurrentProcessId;
    memcpy(p+FIX_IAT,&api,sizeof api);
    if(mprotect(p,sizeof fixture,PROT_READ)||
       mprotect(p+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    entry_fn entry=(entry_fn)(p+FIX_ENTRY);
    if(install_policy()) return 75;
    uint64_t value=entry(7);
    if(calls!=1 || !supplied_pid || value!=(uint64_t)supplied_pid+7) return 73;
    struct frame result={MAGIC,VERSION,(uint32_t)value};
    if(transfer(SYS_write,1,&result,sizeof result)) return 74;
    _exit(0);
}
