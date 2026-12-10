/* Build-only import library. */
__declspec(dllexport) void *CreateFileA(const char *p,unsigned long a,unsigned long s,void *sa,unsigned long d,unsigned long f,void *t) {(void)p;(void)a;(void)s;(void)sa;(void)d;(void)f;(void)t;return 0;}
__declspec(dllexport) int ReadFile(void *h,void *b,unsigned long n,unsigned long *r,void *o) {(void)h;(void)b;(void)n;(void)r;(void)o;return 0;}
__declspec(dllexport) int WriteFile(void *h,const void *b,unsigned long n,unsigned long *r,void *o) {(void)h;(void)b;(void)n;(void)r;(void)o;return 0;}
__declspec(dllexport) int CloseHandle(void *h) {(void)h;return 0;}
__declspec(dllexport) int FlushFileBuffers(void *h) {(void)h;return 0;}
__declspec(dllexport) int SetFilePointerEx(void *h,long long n,long long *out,unsigned long method) {(void)h;(void)n;(void)out;(void)method;return 0;}
__declspec(dllexport) unsigned long GetLastError(void) {return 0;}

__declspec(dllexport) void *CreateFileW(const unsigned short *p,unsigned long a,unsigned long s,void *sa,unsigned long d,unsigned long f,void *t) {(void)p;(void)a;(void)s;(void)sa;(void)d;(void)f;(void)t;return 0;}
