/* Owned test application, writes actual files via the host broker. */
typedef unsigned long DWORD;
typedef void *HANDLE;
#define BAD ((HANDLE)(unsigned long long)-1)
#define R 0x80000000UL
#define W 0x40000000UL
__declspec(dllimport) HANDLE CreateFileA(const char *,DWORD,DWORD,void *,DWORD,DWORD,HANDLE);
__declspec(dllimport) HANDLE CreateFileW(const unsigned short *,DWORD,DWORD,void *,DWORD,DWORD,HANDLE);
__declspec(dllimport) int ReadFile(HANDLE,void *,DWORD,DWORD *,void *);
__declspec(dllimport) int WriteFile(HANDLE,const void *,DWORD,DWORD *,void *);
__declspec(dllimport) int CloseHandle(HANDLE);
__declspec(dllimport) int FlushFileBuffers(HANDLE);
__declspec(dllimport) int SetFilePointerEx(HANDLE,long long,long long *,DWORD);
__declspec(dllimport) DWORD GetLastError(void);
typedef long LONG;
typedef void *HKEY;
#define HKCU ((HKEY)(unsigned long long)0xffffffff80000001ULL)
__declspec(dllimport) LONG RegCreateKeyExW(HKEY,const unsigned short *,DWORD,unsigned short *,DWORD,DWORD,void *,HKEY *,DWORD *);
__declspec(dllimport) LONG RegOpenKeyExW(HKEY,const unsigned short *,DWORD,DWORD,HKEY *);
__declspec(dllimport) LONG RegSetValueExW(HKEY,const unsigned short *,DWORD,DWORD,const void *,DWORD);
__declspec(dllimport) LONG RegQueryValueExW(HKEY,const unsigned short *,DWORD *,DWORD *,void *,DWORD *);
__declspec(dllimport) LONG RegDeleteValueW(HKEY,const unsigned short *);
__declspec(dllimport) LONG RegCloseKey(HKEY);
static const unsigned short key[]={83,111,102,116,119,97,114,101,92,83,101,116,116,105,110,103,115,0};
static const unsigned short number[]={78,117,109,98,101,114,0};
static const unsigned short theme[]={84,104,101,109,101,0};
static const unsigned short scratch[]={84,101,109,112,0};

typedef unsigned int U;
typedef unsigned long D;
typedef unsigned long long Q;
typedef struct __attribute__((packed)) {unsigned short tag,channels;D rate,average;unsigned short align,bits,extra;} Format;
typedef struct {unsigned char *data;D length,recorded;Q user;D flags,loops;void *next;Q reserved;} Header;
typedef struct {void *h;Format f;Header hdr;short samples[32];} Buffers;
__declspec(dllimport) U waveOutOpen(void **,U,const Format *,Q,Q,D);
__declspec(dllimport) U waveOutPrepareHeader(void *,Header *,U);
__declspec(dllimport) U waveOutWrite(void *,Header *,U);
__declspec(dllimport) U waveOutUnprepareHeader(void *,Header *,U);
__declspec(dllimport) U waveOutReset(void *);
__declspec(dllimport) U waveOutClose(void *);

struct buffers {Buffers audio;unsigned char data[256];DWORD count;HKEY key;DWORD value,type,size;};
static int equal(const unsigned char *p,const char *q,DWORD n) {
    for(DWORD i=0;i<n;i++) if(p[i]!=(unsigned char)q[i]) return 0;
    return 1;
}
__declspec(dllimport) DWORD GetCurrentProcessId(void);
__declspec(dllimport) const unsigned short *GetCommandLineW(void);
__declspec(dllimport) void *GetModuleHandleW(const unsigned short *);
__declspec(dllimport) DWORD GetModuleFileNameW(void *,unsigned short *,DWORD);
__declspec(dllimport) void SetLastError(DWORD);
__declspec(dllimport) void *VirtualAlloc(void *,Q,DWORD,DWORD);
__declspec(dllimport) int VirtualProtect(void *,Q,DWORD,DWORD *);
__declspec(dllimport) int VirtualFree(void *,Q,DWORD);
static int same(const unsigned short *a,const unsigned short *b) {
    for(;*a==*b;++a,++b) if(!*a) return 1;
    return 0;
}
static int context(unsigned short *buf) {
    static const unsigned short path[]={67,58,92,87,105,110,83,116,121,108,101,92,102,105,120,116,117,114,101,46,101,120,101,0};
    static const unsigned short cmd[]={34,67,58,92,87,105,110,83,116,121,108,101,92,102,105,120,116,117,114,101,46,101,120,101,34,32,45,45,116,101,115,116,0};
    SetLastError(0);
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


__declspec(dllimport) HANDLE CreateEventW(void *,int,int,const unsigned short *);
__declspec(dllimport) int SetEvent(HANDLE);
__declspec(dllimport) int ResetEvent(HANDLE);
__declspec(dllimport) DWORD WaitForSingleObject(HANDLE,DWORD);
__declspec(dllimport) void *LoadLibraryA(const char *);
__declspec(dllimport) void *GetProcAddress(void *,const char *);
__declspec(dllimport) int FreeLibrary(void *);
typedef int (*DependencyFunction)(int);

/* The owned dependency remains loaded while the other services are in use. */
static int open_test_dependency(HANDLE *library,DependencyFunction *function) {
    if(LoadLibraryA("missing.dll")) return 0;
    *library=LoadLibraryA("dependency.dll");
    if(!*library||LoadLibraryA("DEPENDENCY.DLL")!=*library) return 0;
    *function=(DependencyFunction)GetProcAddress(*library,"demo");
    if(!*function||GetProcAddress(*library,(const char *)1)!=(void *)*function) return 0;
    if(GetProcAddress(*library,"missing")||(*function)(41)!=42) return 0;
    return FreeLibrary(*library)!=0;
}

__declspec(dllimport) DWORD GetCurrentThreadId(void);
extern unsigned long long gui_entry(unsigned long long,void *);
unsigned long long entry(unsigned long long mode,struct buffers *b) {
    _Static_assert(sizeof(struct buffers)<=1024,"separate GUI arena");
    if(!GetCurrentThreadId()||GetLastError()) return 58;
    HANDLE a=CreateFileA("C:\\Documents\\project.txt",R|W,0,0,1,128,0);
    if(a==BAD) return 1;
    if(RegCreateKeyExW(HKCU,key,0,0,0,3,0,&b->key,0)) return 20;
    if((HANDLE)b->key==a) return 21;
    if(CloseHandle(b->key)||GetLastError()!=6||RegCloseKey(a)!=6) return 22;
    b->value=42;
    if(RegSetValueExW(b->key,number,0,4,&b->value,4)) return 23;
    Buffers *v=&b->audio;
    v->f.tag=1;v->f.channels=2;v->f.rate=44100;v->f.average=176400;v->f.align=4;v->f.bits=16;v->f.extra=0;
    if(waveOutOpen(&v->h,~0u,&v->f,0,0,0)||!v->h||v->h==a||v->h==b->key)return 30;
    if(CloseHandle(v->h)||GetLastError()!=6||RegCloseKey(v->h)!=6||waveOutReset(a)!=5||GetLastError()!=6)return 31;
    DWORD pid=GetCurrentProcessId();
    if(!pid)return 41;
    volatile DWORD *mem=VirtualAlloc(0,4096,0x3000,4);
    DWORD *old=VirtualAlloc(0,4096,0x3000,4);
    if(!mem||!old||*mem||*old||VirtualAlloc(0,4097,0x3000,4)||VirtualAlloc(0,4096,0x3000,0x40))return 42+1;
    if(context((unsigned short *)old))return 44;
    *mem=pid;
    if(!VirtualProtect((void *)mem,4096,2,old)||*old!=4||*mem!=pid)return 45;
    if(mode==3){*mem=0;return 46;}
    if(mode==4){if(!VirtualFree((void *)mem,0,0x8000))return 47;return *mem;}
    HANDLE event=CreateEventW(0,1,0,0);
    if(!event||event==a||WaitForSingleObject(event,0)!=258||SetEvent(a))return 52;
    if(!SetEvent(event)||WaitForSingleObject(event,0)!=0)return 53;
    HANDLE library;
    DependencyFunction dependency;
    if(!open_test_dependency(&library,&dependency)) return 55;
    if(gui_entry(mode,(unsigned char *)b+1024)!=42)return 40;
    if(dependency(41)!=42||!FreeLibrary(library)||GetProcAddress(library,"demo")||FreeLibrary(library)) return 56;
    if(mode==5) return (unsigned long long)dependency(0);
    if(!ResetEvent(event)||WaitForSingleObject(event,0)!=258||!CloseHandle(event)||SetEvent(event))return 54;
    if(*mem!=pid)return 48;
    v->hdr.data=(unsigned char *)v->samples;v->hdr.length=64;
    for(int i=0;i<32;i++)v->samples[i]=(short)(i*97-1500);
    if(waveOutPrepareHeader(v->h,&v->hdr,sizeof v->hdr)||waveOutWrite(v->h,&v->hdr,sizeof v->hdr))return 32;
    const char *value="WinStyle project";
    for(unsigned i=0;i<16;i++) b->data[i]=(unsigned char)value[i];
    if(!WriteFile(a,b->data,16,&b->count,0)||b->count!=16||!FlushFileBuffers(a)) return 2;
    if(!SetFilePointerEx(a,0,0,0)||!ReadFile(a,b->data,256,&b->count,0)||
       b->count!=16||!equal(b->data,value,16)) return 3;
    if(!ReadFile(a,b->data,1,&b->count,0)||b->count) return 4;
    if(ReadFile(a,(void *)1,1,&b->count,0)||GetLastError()!=87) return 5;
    if(!CloseHandle(a)||CloseHandle(a)||GetLastError()!=6) return 6;
    if(CreateFileA("C:\\Documents\\project.txt",W,0,0,1,128,0)!=BAD||GetLastError()!=80) return 7;
    HANDLE h=CreateFileA("D:\\Projects\\native.txt",R,0,0,3,128,0);
    if(h==BAD||!ReadFile(h,b->data,256,&b->count,0)||b->count!=11||
       !equal(b->data,"native file",11)) return 8;
    if(WriteFile(h,b->data,1,&b->count,0)||!CloseHandle(h)) return 9;
    if(CreateFileA("C:\\WinStyle\\Runtime\\engine.dll",W,0,0,3,128,0)!=BAD||GetLastError()!=5) return 10;
    if(CreateFileA("C:\\System\\private",R,0,0,3,128,0)!=BAD||GetLastError()!=5) return 11;
    if(CreateFileA("C:\\Documents\\..\\private",R,0,0,3,128,0)!=BAD) return 12;
    h=CreateFileA("D:\\Projects\\track.flp",W,0,0,1,128,0);
    if(h==BAD||!WriteFile(h,b->data,11,&b->count,0)||!CloseHandle(h)) return 13;
    static const unsigned short wide[]={67,58,92,68,111,99,117,109,101,110,116,115,92,1052,1091,1079,1099,1082,1072,32,55356,57269,46,116,120,116,0};
    static const unsigned short bad[]={67,58,92,0xd800,0};
    h=CreateFileW(wide,W,0,0,1,128,0);
    if(h==BAD||!WriteFile(h,b->data,11,&b->count,0)||!CloseHandle(h)) return 14;
    if(CreateFileW(bad,W,0,0,1,128,0)!=BAD) return 15;
    b->size=4;b->value=0;
    if(RegQueryValueExW(b->key,number,0,&b->type,&b->value,&b->size)||b->value!=42||b->type!=4) return 24;
    if(RegSetValueExW(b->key,scratch,0,4,&b->value,4)||RegDeleteValueW(b->key,scratch)||RegCloseKey(b->key)) return 25;
    if(RegOpenKeyExW(HKCU,key,0,1,&b->key)||RegCloseKey(b->key)) return 26;
    if(waveOutWrite(v->h,&v->hdr,sizeof v->hdr)||waveOutReset(v->h)||waveOutUnprepareHeader(v->h,&v->hdr,sizeof v->hdr)||waveOutClose(v->h))return 33;
    if(!VirtualProtect((void *)mem,4096,4,old)||*old!=2)return 49;
    *mem=42;
    if(!VirtualFree((void *)mem,0,0x8000)||!VirtualFree(old,0,0x8000))return 50;
    volatile DWORD *again=VirtualAlloc(0,4096,0x3000,4);
    if(!again||*again||!VirtualFree((void *)again,0,0x8000))return 51;
    return 42;
}
