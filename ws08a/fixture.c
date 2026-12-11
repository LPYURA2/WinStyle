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
Q entry(Q mode,Buffers *b){
    b->f.tag=1;b->f.channels=2;b->f.rate=44100;b->f.average=176400;b->f.align=4;b->f.bits=8;b->f.extra=0;
    if(waveOutOpen(&b->h,~0u,&b->f,0,0,0)!=32)return 1;
    b->f.bits=16;
    if(waveOutOpen(&b->h,~0u,&b->f,0,0,0)||!b->h)return 2;
    if(mode==1)__builtin_trap();
    b->hdr.data=(unsigned char *)b->samples;b->hdr.length=64;
    for(int i=0;i<32;i++)b->samples[i]=(short)(i*97-1500);
    if(waveOutWrite(b->h,&b->hdr,sizeof b->hdr)!=34)return 3;
    if(waveOutPrepareHeader(b->h,&b->hdr,sizeof b->hdr)||b->hdr.flags!=2)return 4;
    if(waveOutClose(b->h)!=33)return 5;
    if(waveOutWrite(b->h,&b->hdr,sizeof b->hdr)||b->hdr.flags!=3)return 6;
    if(waveOutWrite(b->h,&b->hdr,sizeof b->hdr)||b->hdr.flags!=3)return 7;
    if(waveOutReset(b->h)||waveOutUnprepareHeader(b->h,&b->hdr,sizeof b->hdr)||b->hdr.flags!=1)return 8;
    if(waveOutClose(b->h)||waveOutReset(b->h)!=5)return 9;
    return 42;
}
