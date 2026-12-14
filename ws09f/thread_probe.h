/* Laboratory TLS exercise: only the repository-built thread fixture runs
 * on the worker. Other services still belong to the main thread. */
#ifndef WS09F_THREAD_PROBE_H
#define WS09F_THREAD_PROBE_H
#include <pthread.h>
#include "../runtime/thread.h"

struct ThreadProbeContext {
    unsigned stage;
    unsigned slot_index;
    unsigned main_thread_id;
    unsigned worker_thread_id;
};
_Static_assert(sizeof(struct ThreadProbeContext)==16, "thread fixture ABI");

typedef uint64_t (__attribute__((ms_abi)) *ThreadProbeEntry)(
    uint64_t role, struct ThreadProbeContext *context);

static struct ThreadProbeContext thread_probe_context;
static ThreadProbeEntry thread_probe_entry;
static _Atomic unsigned worker_ready;
static _Atomic unsigned worker_start;
static _Atomic unsigned worker_done;
static _Atomic unsigned worker_failed;
static uint64_t worker_result;

static void wait_for_flag(_Atomic unsigned *flag)
{
    while (!atomic_load_explicit(flag, memory_order_acquire))
        __asm__ volatile("pause");
}

static void *run_tls_worker(void *unused)
{
    (void)unused;
    long native_id = syscall(SYS_gettid);
    if (native_id <= 0 || native_id > UINT32_MAX ||
        install_policy(memory_arena, (uintptr_t)(dll + DLL_CODE))) {
        atomic_store(&worker_failed, 1);
        atomic_store_explicit(&worker_ready, 1, memory_order_release);
        return NULL;
    }
    thread_id = (uint32_t)native_id;
    atomic_store_explicit(&worker_ready, 1, memory_order_release);
    wait_for_flag(&worker_start);
    worker_result = thread_probe_entry(1, &thread_probe_context);
    atomic_store_explicit(&worker_done, 1, memory_order_release);
    /* The restricted worker cannot execute libc's pthread teardown. */
    syscall(SYS_exit, 0);
    __builtin_unreachable();
}

static int prepare_thread_probe(void)
{
    long native_id = syscall(SYS_gettid);
    if (native_id <= 0 || native_id > UINT32_MAX)
        return -1;
    thread_id = (uint32_t)native_id;
    thread_probe_entry = (ThreadProbeEntry)(root + FIX_THREAD_ENTRY);
    pthread_t worker;
    if (pthread_create(&worker, NULL, run_tls_worker, NULL))
        return -1;
    wait_for_flag(&worker_ready);
    return atomic_load(&worker_failed) ? -1 : 0;
}

static int verify_thread_contexts(void)
{
    atomic_store_explicit(&worker_start, 1, memory_order_release);
    if (thread_probe_entry(0, &thread_probe_context) != 42)
        return -1;
    wait_for_flag(&worker_done);
    if (worker_result != 42 ||
        thread_probe_context.main_thread_id != thread_id ||
        !thread_probe_context.worker_thread_id ||
        thread_probe_context.worker_thread_id == thread_id)
        return -1;
    for (unsigned index = 0; index < TLS_SLOTS; ++index)
        if (used[index])
            return -1;
    /* The preceding fixture deliberately exercises error paths. */
    last_error = 0;
    return 0;
}
#endif
