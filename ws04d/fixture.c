/* Owned PE only. No external DLL path or data. */
__declspec(dllimport) void *LoadLibraryA(const char *);
__declspec(dllimport) void *GetProcAddress(void *,const char *);
__declspec(dllimport) int FreeLibrary(void *);
typedef int (*demo_fn)(int);
unsigned long long entry(unsigned long long mode) {
    if(LoadLibraryA("missing.dll") || LoadLibraryA("../dependency.dll") ||
       LoadLibraryA((const char *)1)) return 1;
    void *h=LoadLibraryA("dependency.dll");
    if(!h) return 2;
    void *h2=LoadLibraryA("DEPENDENCY.DLL");
    if(h2!=h) return 3;
    demo_fn f=(demo_fn)GetProcAddress(h,"demo");
    demo_fn g=(demo_fn)GetProcAddress(h,(const char *)1);
    if(!f || g!=f || f(7)!=8 || g(41)!=42) return 4;
    if(GetProcAddress(h,"Demo") || GetProcAddress(h,"missing") ||
       GetProcAddress(h,(const char *)2) || GetProcAddress((void *)1,"demo")) return 5;
    if(!FreeLibrary(h) || f(9)!=10) return 6;
    if(!FreeLibrary(h2)) return 7;
    if(mode==1) return f(0)+90;
    if(GetProcAddress(h,"demo") || FreeLibrary(h)) return 8;
    void *again=LoadLibraryA("dependency.dll");
    if(!again) return 9;
    demo_fn next=(demo_fn)GetProcAddress(again,"demo");
    if(!next || next(4)!=5 || !FreeLibrary(again)) return 10;
    return 42;
}
