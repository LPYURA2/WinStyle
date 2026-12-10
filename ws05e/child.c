/* Fixed owned fixture and two precreated one-shot workers. */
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
#include "../runtime/error.h"
#define COUNT 2u
struct shared {unsigned gates[2],seen[2];};
static struct shared context;
struct worker { _Atomic unsigned ready,start,done; uint32_t tid,result; int opened,assigned; void *arg; };
static struct worker workers[COUNT];
static _Atomic unsigned failure;
static _Thread_local uint32_t tid;
static uintptr_t stack_low,stack_high;
static unsigned char *root;
typedef uint32_t (__attribute__((ms_abi)) *callback_fn)(void *);
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(struct shared *);
static int out_ok(uint32_t *p) {
    uintptr_t x=(uintptr_t)p;
    return x>=stack_low && x<=stack_high-4 && !(x%4);
}
static uint32_t __attribute__((ms_abi,noinline)) get_tid(void) {return tid;}
static struct worker *lookup(void *handle) {
    uintptr_t h=(uintptr_t)handle;
    if(h<1||h>COUNT||!workers[h-1].opened) {last_error=6;return NULL;}
    return workers+h-1;
}
static void * __attribute__((ms_abi,noinline)) create_thread(void *sa,uint64_t stack,void *fn,void *arg,uint32_t flags,uint32_t *out) {
    if(sa||stack||flags||fn!=root+FIX_CALLBACK||(out&&!out_ok(out))||
       (arg!=&context.gates[0]&&arg!=&context.gates[1])) {last_error=87;return NULL;}
    for(unsigned i=0;i<COUNT;i++) if(!workers[i].assigned) {
        struct worker *w=workers+i;
        w->assigned=w->opened=1;
        w->arg=arg;
        if(out) *out=w->tid;
        atomic_store_explicit(&w->start,1,memory_order_release);
        return (void *)(uintptr_t)(i+1);
    }
    last_error=8;return NULL;
}
static uint32_t __attribute__((ms_abi,noinline)) wait_thread(void *handle,uint32_t ms) {
    struct worker *w=lookup(handle);
    if(!w) return UINT32_MAX;
    if(ms!=0&&ms!=UINT32_MAX) {last_error=87;return UINT32_MAX;}
    if(ms==UINT32_MAX) while(!atomic_load_explicit(&w->done,memory_order_acquire)) __asm__ volatile("pause");
    return atomic_load_explicit(&w->done,memory_order_acquire)?0:258;
}
static int __attribute__((ms_abi,noinline)) exit_code(void *handle,uint32_t *out) {
    struct worker *w=lookup(handle);
    if(!w) return 0;
    if(!out_ok(out)) {last_error=87;return 0;}
    *out=atomic_load_explicit(&w->done,memory_order_acquire)?w->result:259;
    return 1;
}
static int __attribute__((ms_abi,noinline)) close_thread(void *handle) {
    struct worker *w=lookup(handle);
    if(!w) return 0;
    w->opened=0;
    return 1;
}
static void *worker_main(void *arg) {
    struct worker *w=arg;
    long id=syscall(SYS_gettid);
    if(id<=0||id>UINT32_MAX||install_policy()) {
        atomic_store(&failure,1);atomic_store(&w->ready,1);return NULL;
    }
    tid=w->tid=(uint32_t)id;
    atomic_store_explicit(&w->ready,1,memory_order_release);
    while(!atomic_load_explicit(&w->start,memory_order_acquire)) __asm__ volatile("pause");
    callback_fn callback=(callback_fn)(root+FIX_CALLBACK);
    w->result=callback(w->arg);
    atomic_store_explicit(&w->done,1,memory_order_release);
    syscall(SYS_exit,0);
    __builtin_unreachable();
}
static int limit(int k,rlim_t v) {struct rlimit r={v,v};return setrlimit(k,&r);}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(root+IAT_##name,&fp,8); } while(0)
int main(int argc,char **argv) {
    if(argc!=2||strcmp(argv[1],"normal")) return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       sysconf(_SC_PAGESIZE)!=4096) return 70;
    pthread_attr_t attr;
    void *stack=NULL;size_t size=0;
    if(pthread_getattr_np(pthread_self(),&attr)) return 70;
    int err=pthread_attr_getstack(&attr,&stack,&size);pthread_attr_destroy(&attr);
    if(err||size<4096||size>UINTPTR_MAX-(uintptr_t)stack) return 70;
    stack_low=(uintptr_t)stack;stack_high=stack_low+size;
    long id=syscall(SYS_gettid);
    if(id<=0||id>UINT32_MAX) return 70;
    tid=(uint32_t)id;
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED) return 70;
    memcpy(root,fixture,sizeof fixture);
    PATCH(CreateThread,create_thread);
    PATCH(WaitForSingleObject,wait_thread);
    PATCH(GetExitCodeThread,exit_code);
    PATCH(CloseHandle,close_thread);
    PATCH(GetCurrentThreadId,get_tid);
    PATCH(GetLastError,get_last_error);
    PATCH(SetLastError,set_last_error);
    if(mprotect(root,sizeof fixture,PROT_READ)||mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    pthread_t threads[COUNT];
    for(unsigned i=0;i<COUNT;i++) if(pthread_create(&threads[i],NULL,worker_main,workers+i)) return 71;
    for(unsigned i=0;i<COUNT;i++) while(!atomic_load_explicit(&workers[i].ready,memory_order_acquire)) __asm__ volatile("pause");
    if(atomic_load(&failure)||install_policy()) _exit(75);
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    if(entry(&context)!=42) _exit(73);
    for(unsigned i=0;i<COUNT;i++) {
        while(!atomic_load_explicit(&workers[i].done,memory_order_acquire)) __asm__ volatile("pause");
        if(workers[i].opened||workers[i].result!=42) _exit(74);
    }
    _exit(0);
}
