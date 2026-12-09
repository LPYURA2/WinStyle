/* Owned Windows PE fixture: unnamed manual-reset event, nonblocking wait. */
typedef unsigned long DWORD;
typedef int BOOL;
typedef void *HANDLE;
__declspec(dllimport) HANDLE CreateEventW(void *,BOOL,BOOL,const unsigned short *);
__declspec(dllimport) BOOL SetEvent(HANDLE);
__declspec(dllimport) BOOL ResetEvent(HANDLE);
__declspec(dllimport) DWORD WaitForSingleObject(HANDLE,DWORD);
__declspec(dllimport) BOOL CloseHandle(HANDLE);
unsigned long long entry(void) {
    HANDLE h=CreateEventW(0,1,0,0);
    if(!h) return 1;
    if(WaitForSingleObject(h,0)!=258) return 2;
    if(!SetEvent(h)) return 3;
    if(WaitForSingleObject(h,0)!=0) return 4;
    if(!ResetEvent(h)) return 5;
    if(WaitForSingleObject(h,0)!=258) return 6;
    if(!CloseHandle(h)) return 7;
    if(SetEvent(h)) return 8;
    if(WaitForSingleObject(h,0)!=0xffffffffUL) return 9;
    if(CloseHandle(h)) return 10;
    return 42;
}
