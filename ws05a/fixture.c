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
typedef int (*demo_fn)(int);
unsigned long long entry(unsigned long long mode) {
    DWORD pid=GetCurrentProcessId();
    if(!pid) return 1;
    volatile DWORD *data=VirtualAlloc(0,4096,0x3000,4);
    DWORD *old=VirtualAlloc(0,4096,0x3000,4);
    if(!data||!old||*data||*old) return 2;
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
