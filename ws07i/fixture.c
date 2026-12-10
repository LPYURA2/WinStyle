typedef unsigned long DWORD;
typedef unsigned short W;
typedef void *H;
typedef unsigned long long U64;
typedef long long L64;
typedef struct {H hwnd;DWORD message;U64 wparam,lparam;DWORD time;long x,y;DWORD reserved;} MSG;
typedef L64 (*PROC)(H,DWORD,U64,L64);
typedef struct {DWORD style;PROC proc;int cls_extra,wnd_extra;H instance,icon,cursor,brush;const W *menu,*name;} WC;
typedef struct {MSG msg;WC wc;} BUFFER;
__declspec(dllimport) H CreateWindowExW(DWORD,const W *,const W *,DWORD,int,int,int,int,H,H,H,void *);
__declspec(dllimport) int ShowWindow(H,int);
__declspec(dllimport) H GetDC(H);
__declspec(dllimport) int ReleaseDC(H,H);
__declspec(dllimport) DWORD SetPixel(H,int,int,DWORD);
__declspec(dllimport) int PeekMessageW(MSG *,H,DWORD,DWORD,DWORD);
__declspec(dllimport) int DestroyWindow(H);
__declspec(dllimport) W RegisterClassW(const WC *);
__declspec(dllimport) int UnregisterClassW(const W *,H);
__declspec(dllimport) L64 DispatchMessageW(const MSG *);
__declspec(dllimport) L64 DefWindowProcW(H,DWORD,U64,L64);
__declspec(dllimport) void PostQuitMessage(int);
__declspec(dllimport) U64 SetTimer(H,U64,DWORD,void *);
__declspec(dllimport) int KillTimer(H,U64);
static const W cls[]={87,83,67,108,97,115,115,0};
static const W title[]={87,105,110,83,116,121,108,101,0};
__declspec(dllexport) L64 callback(H h,DWORD m,U64 w,L64 l){
    if(m==275&&w==17)return 103;
    if(m==2){PostQuitMessage(42);return 0;}
    if(m==256&&w==65){
        H dc=GetDC(h);
        if(!dc||SetPixel(dc,2,3,0x0055aa)!=0x0055aa||!ReleaseDC(h,dc))return -1;
        return 101;
    }
    if(m==513&&l==(1|(2LL<<16)))return 102;
    return DefWindowProcW(h,m,w,l);
}
U64 entry(U64 mode,BUFFER *b){
    MSG *m=&b->msg;
    b->wc.name=cls;b->wc.proc=(PROC)1;
    if(RegisterClassW(&b->wc))return 1;
    b->wc.proc=callback;
    if(!RegisterClassW(&b->wc)||RegisterClassW(&b->wc))return 2;
    H h=CreateWindowExW(0,cls,title,0,0,0,8,6,0,0,0,0);
    if(!h||UnregisterClassW(cls,0))return 3;
    ShowWindow(h,5);
    if(SetTimer(h,17,10,0)!=17||SetTimer(h,0,10,0))return 20;
    if(mode==1)__builtin_trap();
    if(!PeekMessageW(m,0,0,0,0)||m->message!=7||DispatchMessageW(m))return 4;
    if(!PeekMessageW(m,0,0,0,1)||m->message!=7||DispatchMessageW(m))return 5;
    if(!PeekMessageW(m,0,0,0,1)||m->message!=256)return 6;
    m->wparam=66;
    if(DispatchMessageW(m))return 7;
    m->wparam=65;
    if(DispatchMessageW(m)!=101||DispatchMessageW(m))return 8;
    if(!PeekMessageW(m,0,0,0,1)||m->message!=513||DispatchMessageW(m)!=102)return 9;
    if(!PeekMessageW(m,0,0,0,0)||m->message!=275||m->wparam!=17)return 21;
    if(!PeekMessageW(m,0,0,0,1)||DispatchMessageW(m)!=103)return 22;
    if(!KillTimer(h,17)||KillTimer(h,17))return 23;
    if(PeekMessageW(m,0,0,0,1))return 10;
    if(!DestroyWindow(h)||DestroyWindow(h)||!UnregisterClassW(cls,0)||UnregisterClassW(cls,0))return 11;
    if(!PeekMessageW(m,0,0,0,0)||m->message!=18||m->hwnd||m->wparam!=42)return 12;
    if(!PeekMessageW(m,0,0,0,1)||m->message!=18||DispatchMessageW(m))return 13;
    if(PeekMessageW(m,0,0,0,1))return 14;
    return 42;
}
