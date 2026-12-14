/* Build-only import library. */
__declspec(dllexport) void *CreateFileA(const char *p,unsigned long a,unsigned long s,void *sa,unsigned long d,unsigned long f,void *t) {(void)p;(void)a;(void)s;(void)sa;(void)d;(void)f;(void)t;return 0;}
__declspec(dllexport) int ReadFile(void *h,void *b,unsigned long n,unsigned long *r,void *o) {(void)h;(void)b;(void)n;(void)r;(void)o;return 0;}
__declspec(dllexport) int WriteFile(void *h,const void *b,unsigned long n,unsigned long *r,void *o) {(void)h;(void)b;(void)n;(void)r;(void)o;return 0;}
__declspec(dllexport) int CloseHandle(void *h) {(void)h;return 0;}
__declspec(dllexport) int FlushFileBuffers(void *h) {(void)h;return 0;}
__declspec(dllexport) int SetFilePointerEx(void *h,long long n,long long *out,unsigned long method) {(void)h;(void)n;(void)out;(void)method;return 0;}
__declspec(dllexport) unsigned long GetLastError(void) {return 0;}

__declspec(dllexport) void *CreateFileW(const unsigned short *p,unsigned long a,unsigned long s,void *sa,unsigned long d,unsigned long f,void *t) {(void)p;(void)a;(void)s;(void)sa;(void)d;(void)f;(void)t;return 0;}

__declspec(dllexport) unsigned long GetCurrentProcessId(void) {return 0;}
__declspec(dllexport) const unsigned short *GetCommandLineW(void) {return 0;}
__declspec(dllexport) void *GetModuleHandleW(const unsigned short *s) {(void)s;return 0;}
__declspec(dllexport) unsigned long GetModuleFileNameW(void *h,unsigned short *s,unsigned long n) {(void)h;(void)s;(void)n;return 0;}
__declspec(dllexport) void SetLastError(unsigned long v) {(void)v;}

__declspec(dllexport) void *VirtualAlloc(void *a,unsigned long long n,unsigned long t,unsigned long p){(void)a;(void)n;(void)t;(void)p;return 0;}
__declspec(dllexport) int VirtualFree(void *a,unsigned long long n,unsigned long t){(void)a;(void)n;(void)t;return 0;}
__declspec(dllexport) int VirtualProtect(void *a,unsigned long long n,unsigned long p,unsigned long *old){(void)a;(void)n;(void)p;(void)old;return 0;}

__declspec(dllexport) void *CreateEventW(void *a,int b,int c,const unsigned short *d){(void)a;(void)b;(void)c;(void)d;return 0;}
__declspec(dllexport) int SetEvent(void *h){(void)h;return 0;}
__declspec(dllexport) int ResetEvent(void *h){(void)h;return 0;}
__declspec(dllexport) unsigned long WaitForSingleObject(void *h,unsigned long t){(void)h;(void)t;return 0;}

__declspec(dllexport) void *LoadLibraryA(const char *name){(void)name;return 0;}
__declspec(dllexport) void *GetProcAddress(void *module,const char *name){(void)module;(void)name;return 0;}
__declspec(dllexport) int FreeLibrary(void *module){(void)module;return 0;}

__declspec(dllexport) unsigned long GetCurrentThreadId(void) {return 0;}
__declspec(dllexport) unsigned long TlsAlloc(void) {return 0;}
__declspec(dllexport) int TlsFree(unsigned long index) {(void)index;return 0;}
__declspec(dllexport) void *TlsGetValue(unsigned long index) {(void)index;return 0;}
__declspec(dllexport) int TlsSetValue(unsigned long index,void *value) {(void)index;(void)value;return 0;}

__declspec(dllexport) void *CreateThread(void *security,unsigned long long size,void *callback,void *argument,unsigned long flags,unsigned long *id)
{(void)security;(void)size;(void)callback;(void)argument;(void)flags;(void)id;return 0;}
__declspec(dllexport) int GetExitCodeThread(void *handle,unsigned long *code)
{(void)handle;(void)code;return 0;}
