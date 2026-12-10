/* Build-time import library only, not an implementation. */
__declspec(dllexport) unsigned long GetCurrentThreadId(void) {return 0;}
__declspec(dllexport) unsigned long GetLastError(void) {return 0;}
__declspec(dllexport) void SetLastError(unsigned long v) {(void)v;}
__declspec(dllexport) unsigned long TlsAlloc(void) {return 0;}
__declspec(dllexport) int TlsFree(unsigned long i) {(void)i;return 0;}
__declspec(dllexport) void *TlsGetValue(unsigned long i) {(void)i;return 0;}
__declspec(dllexport) int TlsSetValue(unsigned long i,void *v) {(void)i;(void)v;return 0;}
