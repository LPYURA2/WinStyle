/* Owned-fixture thread lifecycle. Main-thread API calls only.
 * Workers use private stacks and a fixed callback; no general thread launcher. */
#ifndef WS09G_THREAD_LIFECYCLE_H
#define WS09G_THREAD_LIFECYCLE_H

#define WORKER_COUNT 2u
#define THREAD_HANDLE_TAG (UINT64_C(1) << 62)
#define THREAD_HANDLE_MASK (UINT64_C(3) << 62)
#define WAIT_FAILED UINT32_MAX

struct LifecycleWorker {
    _Atomic unsigned ready, started, completed;
    uint32_t native_id, result;
    unsigned assigned, handle_open;
    void *argument;
};

static struct LifecycleWorker lifecycle_workers[WORKER_COUNT];
static _Atomic unsigned lifecycle_failed;
static unsigned char *lifecycle_buffer;

typedef uint32_t (__attribute__((ms_abi)) *WorkerCallback)(void *);
typedef uint64_t (__attribute__((ms_abi)) *LifecycleEntry)(void *);

static int is_thread_handle(const void *handle)
{
    return ((uintptr_t)handle & THREAD_HANDLE_MASK) == THREAD_HANDLE_TAG;
}

static struct LifecycleWorker *find_lifecycle_worker(void *handle)
{
    uintptr_t value = (uintptr_t)handle;
    if (!is_thread_handle(handle)) {
        last_error = 6;
        return NULL;
    }
    uintptr_t index = value ^ THREAD_HANDLE_TAG;
    if (!index || index > WORKER_COUNT || !lifecycle_workers[index - 1].handle_open) {
        last_error = 6;
        return NULL;
    }
    return &lifecycle_workers[index - 1];
}

static int lifecycle_output_valid(uint32_t *output)
{
    uintptr_t address = (uintptr_t)output;
    uintptr_t begin = (uintptr_t)lifecycle_buffer;
    return address >= begin + 8 && address <= begin + 20 && !(address % 4);
}

static void * __attribute__((ms_abi,noinline)) create_lifecycle_thread(
    void *security, uint64_t stack_size, void *callback, void *argument,
    uint32_t flags, uint32_t *output_id)
{
    if (security || stack_size || flags || callback != root + FIX_WORKER_CALLBACK ||
        (argument != lifecycle_buffer && argument != lifecycle_buffer + 4) ||
        (output_id && !lifecycle_output_valid(output_id))) {
        last_error = 87;
        return NULL;
    }
    for (unsigned index = 0; index < WORKER_COUNT; ++index) {
        struct LifecycleWorker *worker = &lifecycle_workers[index];
        if (worker->assigned)
            continue;
        worker->assigned = worker->handle_open = 1;
        worker->argument = argument;
        if (output_id)
            *output_id = worker->native_id;
        atomic_store_explicit(&worker->started, 1, memory_order_release);
        return (void *)(uintptr_t)(THREAD_HANDLE_TAG | (index + 1));
    }
    last_error = 8;
    return NULL;
}

static uint32_t wait_for_lifecycle_thread(void *handle, uint32_t milliseconds)
{
    struct LifecycleWorker *worker = find_lifecycle_worker(handle);
    if (!worker)
        return WAIT_FAILED;
    if (milliseconds != 0 && milliseconds != UINT32_MAX) {
        last_error = 87;
        return WAIT_FAILED;
    }
    if (milliseconds == UINT32_MAX)
        wait_for_flag(&worker->completed);
    return atomic_load_explicit(&worker->completed, memory_order_acquire) ? 0 : 258;
}

static int __attribute__((ms_abi,noinline)) get_lifecycle_exit_code(void *handle, uint32_t *output)
{
    struct LifecycleWorker *worker = find_lifecycle_worker(handle);
    if (!worker)
        return 0;
    if (!lifecycle_output_valid(output)) {
        last_error = 87;
        return 0;
    }
    *output = atomic_load_explicit(&worker->completed, memory_order_acquire)
        ? worker->result : 259;
    return 1;
}

static int close_lifecycle_handle(void *handle)
{
    struct LifecycleWorker *worker = find_lifecycle_worker(handle);
    if (!worker)
        return 0;
    worker->handle_open = 0;
    return 1;
}

static void *run_lifecycle_worker(void *argument)
{
    struct LifecycleWorker *worker = argument;
    long id = syscall(SYS_gettid);
    if (id <= 0 || id > UINT32_MAX ||
        install_policy(memory_arena, (uintptr_t)(dll + DLL_CODE))) {
        atomic_store(&lifecycle_failed, 1);
        atomic_store_explicit(&worker->ready, 1, memory_order_release);
        return NULL;
    }
    thread_id = worker->native_id = (uint32_t)id;
    atomic_store_explicit(&worker->ready, 1, memory_order_release);
    wait_for_flag(&worker->started);
    WorkerCallback callback = (WorkerCallback)(root + FIX_WORKER_CALLBACK);
    worker->result = callback(worker->argument);
    atomic_store_explicit(&worker->completed, 1, memory_order_release);
    syscall(SYS_exit, 0);
    __builtin_unreachable();
}

static int prepare_lifecycle_workers(void)
{
    /* Separate from file/audio buffers and GUI buffers. */
    lifecycle_buffer = arena + 2048;
    pthread_t workers[WORKER_COUNT];
    for (unsigned index = 0; index < WORKER_COUNT; ++index)
        if (pthread_create(&workers[index], NULL, run_lifecycle_worker,
                           &lifecycle_workers[index]))
            return -1;
    for (unsigned index = 0; index < WORKER_COUNT; ++index)
        wait_for_flag(&lifecycle_workers[index].ready);
    return atomic_load(&lifecycle_failed) ? -1 : 0;
}

static int verify_thread_lifecycle(void)
{
    LifecycleEntry entry = (LifecycleEntry)(root + FIX_LIFECYCLE_ENTRY);
    if (entry(lifecycle_buffer) != 42)
        return -1;
    for (unsigned index = 0; index < WORKER_COUNT; ++index) {
        struct LifecycleWorker *worker = &lifecycle_workers[index];
        if (!worker->assigned || worker->handle_open)
            return -1;
        wait_for_flag(&worker->completed);
        if (worker->result != 42)
            return -1;
    }
    last_error = 0;
    return 0;
}
#endif
