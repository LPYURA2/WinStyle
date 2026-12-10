typedef unsigned long DWORD;
typedef long LONG;
typedef void *HKEY;
#define HKCU ((HKEY)(unsigned long long)0xffffffff80000001ULL)
__declspec(dllimport) LONG RegCreateKeyExW(HKEY,const unsigned short *,DWORD,unsigned short *,DWORD,DWORD,void *,HKEY *,DWORD *);
__declspec(dllimport) LONG RegOpenKeyExW(HKEY,const unsigned short *,DWORD,DWORD,HKEY *);
__declspec(dllimport) LONG RegSetValueExW(HKEY,const unsigned short *,DWORD,DWORD,const void *,DWORD);
__declspec(dllimport) LONG RegQueryValueExW(HKEY,const unsigned short *,DWORD *,DWORD *,void *,DWORD *);
__declspec(dllimport) LONG RegDeleteValueW(HKEY,const unsigned short *);
__declspec(dllimport) LONG RegCloseKey(HKEY);
struct buffers {HKEY h;DWORD type,size,value;unsigned short text[32];};
static const unsigned short key[]={83,111,102,116,119,97,114,101,92,83,101,116,116,105,110,103,115,0};
static const unsigned short number[]={78,117,109,98,101,114,0};
static const unsigned short theme[]={84,104,101,109,101,0};
static const unsigned short scratch[]={84,101,109,112,0};
unsigned long long entry(unsigned long long mode,struct buffers *b) {
    if(mode!=1) {
        if(RegCreateKeyExW(HKCU,key,0,0,0,3,0,&b->h,0)) return 1;
        b->value=42;
        if(RegSetValueExW(b->h,number,0,4,&b->value,4)) return 2;
        b->text[0]=0x422;b->text[1]=0x451;b->text[2]=0;
        if(RegSetValueExW(b->h,theme,0,1,b->text,6)) return 3;
        if(mode==2) __builtin_trap();
        if(RegSetValueExW(b->h,scratch,0,3,&b->value,4)||RegDeleteValueW(b->h,scratch)) return 4;
        if(RegCloseKey(b->h)) return 5;
    }
    if(RegOpenKeyExW(HKCU,key,0,1,&b->h)) return 6;
    b->size=0;
    if(RegQueryValueExW(b->h,number,0,&b->type,0,&b->size)||b->size!=4||b->type!=4) return 7;
    b->size=1;
    if(RegQueryValueExW(b->h,number,0,&b->type,&b->value,&b->size)!=234||b->size!=4) return 8;
    b->size=4;b->value=0;
    if(RegQueryValueExW(b->h,number,0,&b->type,&b->value,&b->size)||b->value!=42||b->type!=4) return 9;
    b->size=64;
    if(RegQueryValueExW(b->h,theme,0,&b->type,b->text,&b->size)||b->size!=6||b->type!=1||b->text[0]!=0x422||b->text[1]!=0x451||b->text[2]) return 10;
    if(RegSetValueExW(b->h,number,0,4,&b->value,4)!=5) return 11;
    if(RegQueryValueExW(b->h,number,0,0,(void *)1,&b->size)!=87) return 12;
    if(RegCloseKey(b->h)||RegCloseKey(b->h)!=6) return 13;
    if(RegOpenKeyExW((HKEY)1,key,0,1,&b->h)!=87) return 14;
    return 42;
}
