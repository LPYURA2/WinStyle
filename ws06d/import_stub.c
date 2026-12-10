typedef unsigned long DWORD;
typedef long LONG;
typedef void *HKEY;
__declspec(dllexport) LONG RegCreateKeyExW(HKEY h,const unsigned short *s,DWORD r,unsigned short *c,DWORD o,DWORD a,void *sa,HKEY *out,DWORD *d) {(void)h;(void)s;(void)r;(void)c;(void)o;(void)a;(void)sa;(void)out;(void)d;return 0;}
__declspec(dllexport) LONG RegOpenKeyExW(HKEY h,const unsigned short *s,DWORD o,DWORD a,HKEY *out) {(void)h;(void)s;(void)o;(void)a;(void)out;return 0;}
__declspec(dllexport) LONG RegSetValueExW(HKEY h,const unsigned short *n,DWORD r,DWORD t,const void *d,DWORD z) {(void)h;(void)n;(void)r;(void)t;(void)d;(void)z;return 0;}
__declspec(dllexport) LONG RegQueryValueExW(HKEY h,const unsigned short *n,DWORD *r,DWORD *t,void *d,DWORD *z) {(void)h;(void)n;(void)r;(void)t;(void)d;(void)z;return 0;}
__declspec(dllexport) LONG RegDeleteValueW(HKEY h,const unsigned short *n) {(void)h;(void)n;return 0;}
__declspec(dllexport) LONG RegCloseKey(HKEY h) {(void)h;return 0;}
