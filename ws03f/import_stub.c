/* Build-only import library, never loaded or executed. */
__declspec(dllexport) void *CreateEventW(void *a,int b,int c,const unsigned short *d) {
    (void)a;(void)b;(void)c;(void)d;return 0;
}
__declspec(dllexport) int SetEvent(void *h) {(void)h;return 0;}
__declspec(dllexport) int ResetEvent(void *h) {(void)h;return 0;}
__declspec(dllexport) unsigned long WaitForSingleObject(void *h,unsigned long t) {(void)h;(void)t;return 0;}
__declspec(dllexport) int CloseHandle(void *h) {(void)h;return 0;}
