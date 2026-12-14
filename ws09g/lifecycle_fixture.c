/* Independently authored fixed lifecycle test, not application code. */
typedef unsigned long DWORD;
typedef unsigned long long SIZE;
typedef void *HANDLE;
typedef DWORD (*WorkerFunction)(void *);
__declspec(dllimport) HANDLE CreateThread(void *, SIZE, WorkerFunction, void *, DWORD, DWORD *);
__declspec(dllimport) DWORD WaitForSingleObject(HANDLE, DWORD);
__declspec(dllimport) int GetExitCodeThread(HANDLE, DWORD *);
__declspec(dllimport) int CloseHandle(HANDLE);
__declspec(dllimport) DWORD GetCurrentThreadId(void);
__declspec(dllimport) DWORD GetLastError(void);
__declspec(dllimport) void SetLastError(DWORD);

struct LifecycleContext {
    unsigned gates[2];
    DWORD identifiers[2];
    DWORD exit_code;
    DWORD reserved;
};

__declspec(dllexport) DWORD worker_callback(void *argument)
{
    unsigned *gate = argument;
    if (GetLastError())
        return 90;
    SetLastError(44);
    while (!__atomic_load_n(gate, __ATOMIC_ACQUIRE))
        __asm__ volatile("pause");
    return GetLastError() == 44 && GetCurrentThreadId() != 0 ? 42 : 91;
}

__declspec(dllexport) unsigned long long lifecycle_entry(struct LifecycleContext *context)
{
    SetLastError(123);
    if (CreateThread(0, 0, (WorkerFunction)1, 0, 0, 0) || GetLastError() != 87)
        return 1;
    HANDLE first = CreateThread(0, 0, worker_callback, &context->gates[0], 0, &context->identifiers[0]);
    HANDLE second = CreateThread(0, 0, worker_callback, &context->gates[1], 0, &context->identifiers[1]);
    if (!first || !second || first == second ||
        !context->identifiers[0] || !context->identifiers[1] ||
        context->identifiers[0] == context->identifiers[1] ||
        context->identifiers[0] == GetCurrentThreadId() ||
        context->identifiers[1] == GetCurrentThreadId())
        return 2;
    if (CreateThread(0, 0, worker_callback, &context->gates[0], 0, 0) ||
        GetLastError() != 8)
        return 3;
    if (WaitForSingleObject(first, 0) != 258 ||
        !GetExitCodeThread(first, &context->exit_code) || context->exit_code != 259)
        return 4;
    if (GetExitCodeThread(first, (DWORD *)1) || GetLastError() != 87)
        return 5;
    if (WaitForSingleObject(first, 1) != 0xffffffffUL || GetLastError() != 87)
        return 6;
    __atomic_store_n(&context->gates[0], 1, __ATOMIC_RELEASE);
    if (WaitForSingleObject(first, 0xffffffffUL) != 0 ||
        !GetExitCodeThread(first, &context->exit_code) || context->exit_code != 42)
        return 7;
    if (!CloseHandle(first) || CloseHandle(first) || GetLastError() != 6)
        return 8;
    if (WaitForSingleObject(first, 0) != 0xffffffffUL || GetLastError() != 6)
        return 9;
    if (!CloseHandle(second))
        return 10;
    __atomic_store_n(&context->gates[1], 1, __ATOMIC_RELEASE);
    if (GetExitCodeThread(second, &context->exit_code) || GetLastError() != 6)
        return 11;
    return 42;
}
