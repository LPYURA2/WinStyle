/* Owned PE only. Fixed worker callbacks and private stacks. */
typedef unsigned long DWORD;
typedef unsigned long long SIZE;
typedef void *HANDLE;
typedef DWORD (*start_fn)(void *);
__declspec(dllimport) HANDLE CreateThread(void *,SIZE,start_fn,void *,DWORD,DWORD *);
__declspec(dllimport) DWORD WaitForSingleObject(HANDLE,DWORD);
__declspec(dllimport) int GetExitCodeThread(HANDLE,DWORD *);
__declspec(dllimport) int CloseHandle(HANDLE);
__declspec(dllimport) DWORD GetCurrentThreadId(void);
__declspec(dllimport) DWORD GetLastError(void);
__declspec(dllimport) void SetLastError(DWORD);
struct shared {unsigned gates[2],seen[2];};
__declspec(dllexport) DWORD callback(void *arg) {
    unsigned *p=arg;
    if(GetLastError()) return 90;
    SetLastError(44);
    while(!__atomic_load_n(p,__ATOMIC_ACQUIRE)) __asm__ volatile("pause");
    return GetLastError()==44 && GetCurrentThreadId()!=0?42:91;
}
unsigned long long entry(struct shared *s) {
    DWORD id0=0,id1=0,out=0;
    SetLastError(123);
    if(CreateThread(0,0,(start_fn)1,0,0,0)||GetLastError()!=87) return 1;
    HANDLE a=CreateThread(0,0,callback,&s->gates[0],0,&id0);
    HANDLE b=CreateThread(0,0,callback,&s->gates[1],0,&id1);
    if(!a||!b||a==b||!id0||!id1||id0==id1||
       id0==GetCurrentThreadId()||id1==GetCurrentThreadId()) return 2;
    if(CreateThread(0,0,callback,&s->gates[0],0,0)||GetLastError()!=8) return 3;
    if(WaitForSingleObject(a,0)!=258||!GetExitCodeThread(a,&out)||out!=259) return 4;
    if(GetExitCodeThread(a,(DWORD *)1)||GetLastError()!=87) return 5;
    __atomic_store_n(&s->gates[0],1,__ATOMIC_RELEASE);
    if(WaitForSingleObject(a,0xffffffffUL)!=0||!GetExitCodeThread(a,&out)||out!=42) return 6;
    if(!CloseHandle(a)||CloseHandle(a)||GetLastError()!=6) return 7;
    if(WaitForSingleObject(a,0)!=0xffffffffUL||GetLastError()!=6) return 8;
    if(!CloseHandle(b)) return 9;
    __atomic_store_n(&s->gates[1],1,__ATOMIC_RELEASE);
    if(GetExitCodeThread(b,&out)||GetLastError()!=6) return 10;
    return 42;
}
