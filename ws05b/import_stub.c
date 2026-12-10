/* Build-only import library, never loaded or executed. */
__declspec(dllexport) void *CreateEventW(void *a,int b,int c,const unsigned short *d) {
    (void)a;(void)b;(void)c;(void)d;return 0;
}
__declspec(dllexport) int SetEvent(void *h) {(void)h;return 0;}
__declspec(dllexport) int ResetEvent(void *h) {(void)h;return 0;}
__declspec(dllexport) unsigned long WaitForSingleObject(void *h,unsigned long t) {(void)h;(void)t;return 0;}
__declspec(dllexport) int CloseHandle(void *h) {(void)h;return 0;}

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

/* Build-only import library, not a Windows implementation. */
__declspec(dllexport) void *LoadLibraryA(const char *s) {(void)s;return 0;}
__declspec(dllexport) void *GetProcAddress(void *h,const char *s) {(void)h;(void)s;return 0;}
__declspec(dllexport) int FreeLibrary(void *h) {(void)h;return 0;}

__declspec(dllexport) unsigned long GetCurrentProcessId(void) {return 0;}

__declspec(dllexport) const unsigned short *GetCommandLineW(void) {return 0;}
__declspec(dllexport) void *GetModuleHandleW(const unsigned short *s) {(void)s;return 0;}
__declspec(dllexport) unsigned long GetModuleFileNameW(void *h,unsigned short *s,unsigned long n) {(void)h;(void)s;(void)n;return 0;}
__declspec(dllexport) unsigned long GetLastError(void) {return 0;}
__declspec(dllexport) void SetLastError(unsigned long v) {(void)v;}
