/* Build-time import library only. */
__declspec(dllexport) void *CreateThread(void *a,unsigned long long b,void *c,void *d,unsigned long e,unsigned long *f) {(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;return 0;}
__declspec(dllexport) unsigned long WaitForSingleObject(void *h,unsigned long t) {(void)h;(void)t;return 0;}
__declspec(dllexport) int GetExitCodeThread(void *h,unsigned long *v) {(void)h;(void)v;return 0;}
__declspec(dllexport) int CloseHandle(void *h) {(void)h;return 0;}
__declspec(dllexport) unsigned long GetCurrentThreadId(void) {return 0;}
__declspec(dllexport) unsigned long GetLastError(void) {return 0;}
__declspec(dllexport) void SetLastError(unsigned long v) {(void)v;}
