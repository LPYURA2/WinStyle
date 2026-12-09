/* Fixed owned fixture; no arbitrary executable input. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"

#define MAGIC 0x32505357u
#define VERSION 2u
enum { CREATE=1, SET=2, RESET=3, WAIT=4, CLOSE=5, DONE=6 };
struct packet { uint32_t magic,version,op,seq; uint64_t arg0,arg1; };
_Static_assert(sizeof(struct packet)==32,"wire size");
static uint32_t seq;
static int broken;
static int transfer(long nr,int fd,void *buf,size_t size) {
    unsigned char *p=buf;
    while(size) {
        long n=syscall(nr,fd,p,size);
        if(n<0 && errno==EINTR) continue;
        if(n<=0 || (size_t)n>size) return -1;
        p+=n; size-=(size_t)n;
    }
    return 0;
}
static int rpc(uint32_t op,uint64_t a,uint64_t b,uint64_t *value) {
    if(broken || seq>=32) return -1;
    struct packet q={MAGIC,VERSION,op,++seq,a,b},r={0};
    if(transfer(SYS_write,1,&q,sizeof q) ||
       transfer(SYS_read,0,&r,sizeof r) ||
       r.magic!=MAGIC || r.version!=VERSION || r.op!=op || r.seq!=seq || r.arg0>1 ||
       (r.arg0 && r.arg1)) { broken=1;return -1; }
    if(r.arg0) return -1;
    *value=r.arg1;
    return 0;
}
static void * __attribute__((ms_abi,noinline)) create(void *sa,int manual,int initial,const unsigned short *name) {
    uint64_t v=0;
    if(sa || name || !manual || rpc(CREATE,initial!=0,0,&v) || !v) return 0;
    return (void *)(uintptr_t)v;
}
static int __attribute__((ms_abi,noinline)) set(void *h) {
    uint64_t v=0; return rpc(SET,(uintptr_t)h,0,&v)==0 && v==1;
}
static int __attribute__((ms_abi,noinline)) reset(void *h) {
    uint64_t v=0; return rpc(RESET,(uintptr_t)h,0,&v)==0 && v==1;
}
static uint32_t __attribute__((ms_abi,noinline)) wait0(void *h,uint32_t ms) {
    uint64_t v=0;
    if(ms || rpc(WAIT,(uintptr_t)h,0,&v) || (v!=0 && v!=258)) return UINT32_MAX;
    return (uint32_t)v;
}
static int __attribute__((ms_abi,noinline)) close_handle(void *h) {
    uint64_t v=0;return rpc(CLOSE,(uintptr_t)h,0,&v)==0 && v==1;
}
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
