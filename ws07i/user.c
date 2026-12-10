typedef unsigned long DWORD;
typedef void *H;
typedef unsigned short W;
__declspec(dllexport) H CreateWindowExW(DWORD ex,const W *cl,const W *title,DWORD style,int x,int y,int w,int h,H parent,H menu,H instance,void *param) {(void)ex;(void)cl;(void)title;(void)style;(void)x;(void)y;(void)w;(void)h;(void)parent;(void)menu;(void)instance;(void)param;return 0;}
__declspec(dllexport) int ShowWindow(H h,int cmd) {(void)h;(void)cmd;return 0;}
__declspec(dllexport) H GetDC(H h) {(void)h;return 0;}
__declspec(dllexport) int ReleaseDC(H h,H dc) {(void)h;(void)dc;return 0;}
__declspec(dllexport) int PeekMessageW(void *m,H h,DWORD a,DWORD b,DWORD remove) {(void)m;(void)h;(void)a;(void)b;(void)remove;return 0;}
__declspec(dllexport) int DestroyWindow(H h) {(void)h;return 0;}

__declspec(dllexport) unsigned short RegisterClassW(const void *p){(void)p;return 0;}
__declspec(dllexport) int UnregisterClassW(const W *p,H h){(void)p;(void)h;return 0;}
__declspec(dllexport) long long DispatchMessageW(const void *p){(void)p;return 0;}
__declspec(dllexport) long long DefWindowProcW(H h,DWORD m,unsigned long long w,long long l){(void)h;(void)m;(void)w;(void)l;return 0;}
__declspec(dllexport) void PostQuitMessage(int n){(void)n;}

__declspec(dllexport) unsigned long long SetTimer(H h,unsigned long long n,DWORD ms,void *cb){(void)h;(void)n;(void)ms;(void)cb;return 0;}
__declspec(dllexport) int KillTimer(H h,unsigned long long n){(void)h;(void)n;return 0;}
