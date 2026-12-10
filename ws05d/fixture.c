/* Own PE, two host-created threads, bounded test context. */
typedef unsigned long DWORD;
__declspec(dllimport) DWORD GetCurrentThreadId(void);
__declspec(dllimport) DWORD GetLastError(void);
__declspec(dllimport) void SetLastError(DWORD);
__declspec(dllimport) DWORD TlsAlloc(void);
__declspec(dllimport) int TlsFree(DWORD);
__declspec(dllimport) void *TlsGetValue(DWORD);
__declspec(dllimport) int TlsSetValue(DWORD,void *);
struct shared {unsigned stage,slot,tid0,tid1;};
static void publish(struct shared *s,unsigned value) {__atomic_store_n(&s->stage,value,__ATOMIC_RELEASE);}
static void wait_stage(struct shared *s,unsigned value) {
    while(__atomic_load_n(&s->stage,__ATOMIC_ACQUIRE)<value) __asm__ volatile("pause");
}
unsigned long long entry(unsigned long long role,struct shared *s) {
    DWORD tid=GetCurrentThreadId();
    if(!tid||GetLastError()) return 1;
    SetLastError(role?222:111);
    if(!role) {
        s->tid0=tid;
        DWORD i=TlsAlloc();
        if(i==0xffffffffUL||!TlsSetValue(i,(void *)11)||GetLastError()!=111) return 2;
        s->slot=i;
        publish(s,1);
        wait_stage(s,2);
        if(s->tid1==tid||!s->tid1||GetLastError()!=111||TlsGetValue(i)!=(void *)11||GetLastError()) return 3;
        if(!TlsFree(i)||TlsFree(i)||GetLastError()!=87) return 4;
        if(TlsAlloc()!=i||TlsGetValue(i)||GetLastError()) return 5;
        if(!TlsSetValue(i,(void *)33)) return 6;
        publish(s,3);
        wait_stage(s,4);
        if(TlsGetValue(i)!=(void *)33||!TlsFree(i)) return 7;
        DWORD slots[16];
        for(unsigned j=0;j<16;j++) {
            slots[j]=TlsAlloc();
            if(slots[j]==0xffffffffUL) return 8;
            for(unsigned k=0;k<j;k++) if(slots[k]==slots[j]) return 9;
        }
        if(TlsAlloc()!=0xffffffffUL||GetLastError()!=8) return 10;
        for(unsigned j=0;j<16;j++) if(!TlsFree(slots[j])) return 11;
    } else {
        s->tid1=tid;
        wait_stage(s,1);
        DWORD i=s->slot;
        if(GetLastError()!=222||TlsGetValue(i)||GetLastError()) return 12;
        if(!TlsSetValue(i,(void *)22)||TlsGetValue(i)!=(void *)22) return 13;
        publish(s,2);
        wait_stage(s,3);
        if(TlsGetValue(i)||GetLastError()||!TlsSetValue(i,(void *)44)) return 14;
        if(TlsGetValue(i)!=(void *)44) return 15;
        if(TlsSetValue(0xffffffffUL,(void *)1)||GetLastError()!=87) return 16;
        publish(s,4);
    }
    return 42;
}
