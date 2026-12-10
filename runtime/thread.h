/* Restricted single-process TLS model with generation-checked slot reuse. */
#ifndef WS_RUNTIME_THREAD_H
#define WS_RUNTIME_THREAD_H
#include <stdatomic.h>
#include "error.h"
#define TLS_SLOTS 16u
static atomic_flag tls_guard=ATOMIC_FLAG_INIT;
static uint64_t generations[TLS_SLOTS];
static unsigned used[TLS_SLOTS];
static _Thread_local uint64_t seen[TLS_SLOTS];
static _Thread_local void *values[TLS_SLOTS];
static _Thread_local uint32_t thread_id;
static void lock_tls(void) {
    while(atomic_flag_test_and_set_explicit(&tls_guard,memory_order_acquire))
        __asm__ volatile("pause");
}
static void unlock_tls(void) {atomic_flag_clear_explicit(&tls_guard,memory_order_release);}
static uint32_t __attribute__((ms_abi,noinline)) get_thread_id(void) {return thread_id;}
static uint32_t __attribute__((ms_abi,noinline)) tls_alloc(void) {
    lock_tls();
    for(unsigned i=0;i<TLS_SLOTS;i++) if(!used[i]&&generations[i]!=UINT64_MAX) {
        ++generations[i];used[i]=1;unlock_tls();return i;
    }
    unlock_tls();last_error=8;return UINT32_MAX;
}
static int __attribute__((ms_abi,noinline)) tls_free(uint32_t i) {
    lock_tls();
    if(i>=TLS_SLOTS||!used[i]) {unlock_tls();last_error=87;return 0;}
    used[i]=0;unlock_tls();return 1;
}
static void * __attribute__((ms_abi,noinline)) tls_get(uint32_t i) {
    lock_tls();
    if(i>=TLS_SLOTS||!used[i]) {unlock_tls();last_error=87;return NULL;}
    void *result=seen[i]==generations[i]?values[i]:NULL;
    unlock_tls();last_error=0;return result;
}
static int __attribute__((ms_abi,noinline)) tls_set(uint32_t i,void *v) {
    lock_tls();
    if(i>=TLS_SLOTS||!used[i]) {unlock_tls();last_error=87;return 0;}
    seen[i]=generations[i];values[i]=v;unlock_tls();return 1;
}
#endif
