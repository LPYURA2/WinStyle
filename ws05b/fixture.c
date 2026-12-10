/* Fixed owned PE: exercise all three runtime subsystems in one process. */
typedef unsigned long DWORD;
typedef unsigned long long SIZE;
typedef void *HANDLE;
__declspec(dllimport) DWORD GetCurrentProcessId(void);
__declspec(dllimport) HANDLE CreateEventW(void *,int,int,const unsigned short *);
__declspec(dllimport) int SetEvent(HANDLE);
__declspec(dllimport) int ResetEvent(HANDLE);
__declspec(dllimport) DWORD WaitForSingleObject(HANDLE,DWORD);
__declspec(dllimport) int CloseHandle(HANDLE);
__declspec(dllimport) void *VirtualAlloc(void *,SIZE,DWORD,DWORD);
__declspec(dllimport) int VirtualFree(void *,SIZE,DWORD);
__declspec(dllimport) int VirtualProtect(void *,SIZE,DWORD,DWORD *);
__declspec(dllimport) void *LoadLibraryA(const char *);
__declspec(dllimport) void *GetProcAddress(void *,const char *);
__declspec(dllimport) int FreeLibrary(void *);
__declspec(dllimport) const unsigned short *GetCommandLineW(void);
__declspec(dllimport) void *GetModuleHandleW(const unsigned short *);
__declspec(dllimport) DWORD GetModuleFileNameW(void *,unsigned short *,DWORD);
__declspec(dllimport) DWORD GetLastError(void);
__declspec(dllimport) void SetLastError(DWORD);
static int same(const unsigned short *a,const unsigned short *b) {
    for(;*a==*b;++a,++b) if(!*a) return 1;
    return 0;
}
static int context(unsigned short *buf) {
    static const unsigned short path[]={67,58,92,87,105,110,83,116,121,108,101,92,102,105,120,116,117,114,101,46,101,120,101,0};
    static const unsigned short cmd[]={34,67,58,92,87,105,110,83,116,121,108,101,92,102,105,120,116,117,114,101,46,101,120,101,34,32,45,45,116,101,115,116,0};
    if(GetLastError()!=0) return 20;
    SetLastError(1234);
    if(GetLastError()!=1234||!same(GetCommandLineW(),cmd)) return 21;
    void *h=GetModuleHandleW(0);
    if(!h||GetLastError()!=1234) return 22;
    if(GetModuleFileNameW(h,buf,64)!=23||!same(buf,path)) return 23;
    if(GetModuleFileNameW(0,buf,4)!=4||buf[0]!=67||buf[1]!=58||buf[2]!=92||buf[3]!=0||GetLastError()!=122) return 24;
    if(GetModuleFileNameW((void *)1,buf,64)||GetLastError()!=6) return 25;
    if(GetModuleFileNameW(0,(unsigned short *)1,64)||GetLastError()!=87) return 26;
    if(GetModuleFileNameW(0,buf,0)||GetLastError()!=122) return 27;
    if(GetModuleFileNameW(0,buf,3000)||GetLastError()!=87) return 28;
    if(GetModuleHandleW(path)||GetLastError()!=126) return 29;
    SetLastError(0);
    return GetLastError()!=0?30:0;
}

typedef int (*demo_fn)(int);
unsigned long long entry(unsigned long long mode) {
    DWORD pid=GetCurrentProcessId();
    if(!pid) return 1;
    volatile DWORD *data=VirtualAlloc(0,4096,0x3000,4);
    DWORD *old=VirtualAlloc(0,4096,0x3000,4);
    if(!data||!old||*data||*old) return 2;
    int c=context((unsigned short *)old);
    if(c) return (unsigned long long)c;
    HANDLE event=CreateEventW(0,1,0,0);
    if(!event||WaitForSingleObject(event,0)!=258) return 3;
    if(mode==1) __builtin_trap();
    void *lib=LoadLibraryA("dependency.dll");
    if(!lib) return 4;
    demo_fn f=(demo_fn)GetProcAddress(lib,"demo");
    if(!f) return 5;
    *data=(DWORD)f(41);
    if(*data!=42||!SetEvent(event)||WaitForSingleObject(event,0)!=0) return 6;
    if(!VirtualProtect((void *)data,4096,2,old)||*old!=4||*data!=42) return 7;
    if(mode==2) { *data=0; return 90; }
    if(!ResetEvent(event)||WaitForSingleObject(event,0)!=258) return 8;
    if(!FreeLibrary(lib)||GetProcAddress(lib,"demo")) return 9;
    if(mode==3) return f(0)+90;
    if(!CloseHandle(event)||SetEvent(event)) return 10;
    if(!VirtualFree((void *)data,0,0x8000)||!VirtualFree(old,0,0x8000)) return 11;
    return 42;
}
