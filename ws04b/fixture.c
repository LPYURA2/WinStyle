/* Owned PE only. Restricted VirtualAlloc family exercise. */
typedef unsigned long DWORD;
typedef unsigned long long SIZE;
__declspec(dllimport) void *VirtualAlloc(void *,SIZE,DWORD,DWORD);
__declspec(dllimport) int VirtualFree(void *,SIZE,DWORD);
__declspec(dllimport) int VirtualProtect(void *,SIZE,DWORD,DWORD *);
#define ALLOC 0x3000u
#define RELEASE 0x8000u
#define RW 4u
#define RO 2u
#define NA 1u

unsigned long long entry(unsigned long long mode) {
    volatile unsigned char *p=VirtualAlloc(0,4096,ALLOC,RW);
    DWORD *old=VirtualAlloc(0,4096,ALLOC,RW);
    if(!p||!old||p[0]||p[4095]||*old) return 1;
    p[0]=91;p[4095]=42;
    if(!VirtualProtect((void *)p,4096,RO,old)||*old!=RW||p[0]!=91) return 2;
    if(mode==1) { p[0]=1; return 90; }
    if(!VirtualProtect((void *)p,4096,RW,old)||*old!=RO) return 3;
    if(VirtualProtect((void *)p,4096,0x40,old)) return 4;
    if(VirtualProtect((void *)p,4096,NA,(DWORD *)p)) return 5;
    if(VirtualProtect((void *)p,4096,NA,(DWORD *)1)) return 6;
    if(VirtualAlloc(0,4097,ALLOC,RW)||VirtualAlloc(0,1,ALLOC,0x40)) return 7;
    if(VirtualFree((void *)p,4096,RELEASE)||VirtualFree((void *)(p+1),0,RELEASE)) return 8;
    if(!VirtualFree((void *)p,0,RELEASE)) return 9;
    if(mode==2) return p[0]+90;
    if(VirtualFree((void *)p,0,RELEASE)) return 10;
    volatile unsigned char *q=VirtualAlloc(0,1,ALLOC,RW);
    if(q!=p||q[0]||q[4095]) return 11;
    void *x=VirtualAlloc(0,1,ALLOC,RO),*y=VirtualAlloc(0,1,ALLOC,NA);
    if(!x||!y||VirtualAlloc(0,1,ALLOC,RW)) return 12;
    if(!VirtualFree(x,0,RELEASE)||!VirtualFree(y,0,RELEASE)||
       !VirtualFree((void *)q,0,RELEASE)||!VirtualFree(old,0,RELEASE)) return 13;
    return 42;
}
