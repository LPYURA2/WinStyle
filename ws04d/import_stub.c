/* Build-only import library, not a Windows implementation. */
__declspec(dllexport) void *LoadLibraryA(const char *s) {(void)s;return 0;}
__declspec(dllexport) void *GetProcAddress(void *h,const char *s) {(void)h;(void)s;return 0;}
__declspec(dllexport) int FreeLibrary(void *h) {(void)h;return 0;}
