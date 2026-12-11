typedef unsigned long DWORD;
typedef unsigned int UINT;
typedef unsigned long long UP;
__declspec(dllexport) UINT waveOutOpen(void **h,UINT d,const void *f,UP c,UP i,DWORD flags){(void)h;(void)d;(void)f;(void)c;(void)i;(void)flags;return 0;}
__declspec(dllexport) UINT waveOutPrepareHeader(void *h,void *b,UINT n){(void)h;(void)b;(void)n;return 0;}
__declspec(dllexport) UINT waveOutWrite(void *h,void *b,UINT n){(void)h;(void)b;(void)n;return 0;}
__declspec(dllexport) UINT waveOutUnprepareHeader(void *h,void *b,UINT n){(void)h;(void)b;(void)n;return 0;}
__declspec(dllexport) UINT waveOutReset(void *h){(void)h;return 0;}
__declspec(dllexport) UINT waveOutClose(void *h){(void)h;return 0;}
