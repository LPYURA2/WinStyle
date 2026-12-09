/* Build-only import library; never executed. */
__declspec(dllexport) void *VirtualAlloc(void *a,unsigned long long n,unsigned long t,unsigned long p) {
    (void)a;(void)n;(void)t;(void)p;return 0;
}
__declspec(dllexport) int VirtualFree(void *a,unsigned long long n,unsigned long t) {
    (void)a;(void)n;(void)t;return 0;
}
__declspec(dllexport) int VirtualProtect(void *a,unsigned long long n,unsigned long p,unsigned long *old) {
    (void)a;(void)n;(void)p;(void)old;return 0;
}
