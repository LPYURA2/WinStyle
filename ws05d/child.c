/* Fixed owned PE. Threads are created by trusted host before individual filters. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdatomic.h>
#include <pthread.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"
#include "../runtime/thread.h"

struct shared {unsigned stage,slot,tid0,tid1;};
static struct shared context;
static _Atomic unsigned ready,go,done,failed;
static unsigned results[2];
static int policy_only;
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t,struct shared *);
static entry_fn entry;
static void *worker(void *arg) {
    uintptr_t role=(uintptr_t)arg;
    long id=syscall(SYS_gettid);
    if(id<=0||id>UINT32_MAX||install_policy()) {
        atomic_store(&failed,1);
        atomic_fetch_add(&ready,1);
        return NULL;
    }
    thread_id=(uint32_t)id;
    atomic_fetch_add_explicit(&ready,1,memory_order_release);
    while(!atomic_load_explicit(&go,memory_order_acquire)) __asm__ volatile("pause");
    unsigned result;
    if(policy_only) {
        result=(syscall(SYS_gettid)==-1 && errno==EPERM &&
                syscall(SYS_mprotect,(void *)((uintptr_t)entry&~(uintptr_t)4095),4096,PROT_READ|PROT_WRITE)==-1 &&
                errno==EPERM)?42:1;
    } else result=(unsigned)entry(role,&context);
    results[role]=result;
    if(result!=42) atomic_store(&failed,1);
    atomic_fetch_add_explicit(&done,1,memory_order_release);
    /* No libc pthread cleanup after the leaf syscall filter. Process ends after test. */
    syscall(SYS_exit,0);
    __builtin_unreachable();
}
static int limit(int k,rlim_t v) {struct rlimit r={v,v};return setrlimit(k,&r);}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(p+IAT_##name,&fp,8); } while(0)
int main(int argc,char **argv) {
    if(argc!=2) return 64;
    policy_only=!strcmp(argv[1],"policy");
    if(!policy_only && strcmp(argv[1],"normal")) return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       sysconf(_SC_PAGESIZE)!=4096) return 70;
    _Static_assert(FIX_ENTRY>=FIX_CODE && FIX_ENTRY<FIX_CODE+FIX_CODE_SIZE,"entry");
    _Static_assert(FIX_CODE+FIX_CODE_SIZE<=sizeof fixture,"code");
    unsigned char *p=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED) return 70;
    memcpy(p,fixture,sizeof fixture);
    PATCH(GetCurrentThreadId,get_thread_id);
    PATCH(GetLastError,get_last_error);
    PATCH(SetLastError,set_last_error);
    PATCH(TlsAlloc,tls_alloc);
    PATCH(TlsFree,tls_free);
    PATCH(TlsGetValue,tls_get);
    PATCH(TlsSetValue,tls_set);
    if(mprotect(p,sizeof fixture,PROT_READ)||mprotect(p+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    entry=(entry_fn)(p+FIX_ENTRY);
    pthread_t workers[2];
    for(uintptr_t i=0;i<2;i++) if(pthread_create(&workers[i],NULL,worker,(void *)i)) return 71;
    while(atomic_load_explicit(&ready,memory_order_acquire)!=2) __asm__ volatile("pause");
    if(atomic_load(&failed)||install_policy()) _exit(75);
    atomic_store_explicit(&go,1,memory_order_release);
    while(atomic_load_explicit(&done,memory_order_acquire)!=2) {
        if(atomic_load(&failed)) _exit(73);
        __asm__ volatile("pause");
    }
    if(atomic_load(&failed)||results[0]!=42||results[1]!=42) _exit(73);
    if(!policy_only) {
        if(!context.tid0||!context.tid1||context.tid0==context.tid1) _exit(74);
        for(unsigned i=0;i<TLS_SLOTS;i++) if(used[i]) _exit(74);
    }
    _exit(0);
}
