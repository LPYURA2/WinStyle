/* Owned Linux-host boundary test in PE format. Not an ordinary Windows app. */
__declspec(dllimport) unsigned long GetCurrentProcessId(void);

unsigned long long entry(unsigned long long a) {
    long long value;
    /* Deliberate direct host getpid request, expected to be rejected by seccomp. */
    __asm__ volatile("syscall" : "=a"(value) : "a"(39LL) : "rcx", "r11", "memory");
    if (value != -1) return 0; /* raw Linux -EPERM */
    return (unsigned long long)GetCurrentProcessId() + a;
}
