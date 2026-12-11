/* Fixed owned fixture. All file operations go to a separate broker. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"

#define MAGIC 0x33505357u
#define VERSION 3u
#define CAP 256u
#define BAD ((void *)UINTPTR_MAX)
enum { OPEN_AUDIO=60,WRITE_AUDIO,RESET_AUDIO,CLOSE_AUDIO,DONE };
struct packet {uint32_t magic,version,op,seq;uint64_t a,b;unsigned char data[CAP];};
_Static_assert(sizeof(struct packet)==288,"wire size");
static unsigned char *root,*arena;
static uint32_t seq;
static int broken;
static int transfer(long nr,int fd,void *buf,size_t n) {
    unsigned char *p=buf;
    while(n) {
        long k=syscall(nr,fd,p,n);
        if(k<0&&errno==EINTR) continue;
        if(k<=0||(size_t)k>n) return -1;
        p+=k;n-=(size_t)k;
    }
    return 0;
}
static uint32_t audio_rpc(struct packet *q,struct packet *r) {
    if(broken||seq>=64) return 1;
    q->magic=MAGIC;q->version=VERSION;q->seq=++seq;
    memset(r,0,sizeof *r);
    if(transfer(SYS_write,1,q,sizeof *q)||transfer(SYS_read,0,r,sizeof *r)||
       r->magic!=MAGIC||r->version!=VERSION||r->op!=q->op||r->seq!=seq||r->a>65535) {
        broken=1;return 1;
    }
    return (uint32_t)r->a;
}
static int range(const void *p,size_t n) {
    uintptr_t x=(uintptr_t)p,b=(uintptr_t)arena;
    return x>=b&&x-b<=4096&&n<=4096-(x-b);
}


typedef struct __attribute__((packed)) {uint16_t tag,channels;uint32_t rate,average;uint16_t align,bits,extra;} Format;
typedef struct {unsigned char *data;uint32_t length,recorded;uint64_t user;uint32_t flags,loops;void *next;uint64_t reserved;} Header;
_Static_assert(sizeof(Format)==18,"WAVEFORMATEX");
_Static_assert(sizeof(Header)==48,"WAVEHDR");
static uint64_t active;
static uint32_t frame;
static Header *prepared;
#define PREPARED 2u
#define COMPLETE 1u
static int aligned(void *p,size_t n,size_t a){return range(p,n)&&!((uintptr_t)p%a);}
static int valid_header(Header *h,uint32_t size) {
    return size==sizeof *h&&aligned(h,sizeof *h,8);
}
static uint32_t __attribute__((ms_abi,noinline)) open_audio(void **out,uint32_t device,const Format *fmt,uint64_t callback,uint64_t instance,uint32_t flags) {
    if(!aligned(out,8,8)||!range(fmt,sizeof *fmt)||callback||instance||flags)return 11;
    if(device!=UINT32_MAX)return 2;
    if(active)return 4;
    Format f;memcpy(&f,fmt,sizeof f);
    if(f.tag!=1||(f.channels!=1&&f.channels!=2)||(f.rate!=22050&&f.rate!=44100&&f.rate!=48000)||f.bits!=16||f.align!=f.channels*2||f.average!=f.rate*f.align||f.extra)return 32;
    struct packet q={.op=OPEN_AUDIO,.a=f.rate,.b=f.channels},r;
    uint32_t status=audio_rpc(&q,&r);
    if(status)return status;
    if(!r.b)return 1;
    active=r.b;frame=f.align;*out=(void *)(uintptr_t)active;return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) prepare_audio(void *h,Header *hdr,uint32_t size) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(!valid_header(hdr,size)||hdr->recorded||hdr->loops||hdr->next||hdr->reserved||!hdr->length||hdr->length>CAP||hdr->length%frame||!range(hdr->data,hdr->length))return 11;
    uintptr_t x=(uintptr_t)hdr,y=(uintptr_t)hdr->data;
    if(x<y+hdr->length&&y<x+sizeof *hdr)return 11;
    if(prepared==hdr&&hdr->flags==PREPARED)return 0;
    if(prepared||hdr->flags)return 11;
    prepared=hdr;hdr->flags=PREPARED;return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) write_audio(void *h,Header *hdr,uint32_t size) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(!valid_header(hdr,size))return 11;
    if(hdr!=prepared||!(hdr->flags&PREPARED))return 34;
    if((hdr->flags&~(PREPARED|COMPLETE))||!hdr->length||hdr->length>CAP||hdr->length%frame||!range(hdr->data,hdr->length))return 11;
    uintptr_t x=(uintptr_t)hdr,y=(uintptr_t)hdr->data;
    if(x<y+hdr->length&&y<x+sizeof *hdr)return 11;
    struct packet q={.op=WRITE_AUDIO,.a=active,.b=hdr->length},r;
    memcpy(q.data,hdr->data,hdr->length);
    uint32_t status=audio_rpc(&q,&r);
    if(!status){if(r.b!=hdr->length)return 1;hdr->flags=PREPARED|COMPLETE;}
    return status;
}
static uint32_t __attribute__((ms_abi,noinline)) unprepare_audio(void *h,Header *hdr,uint32_t size) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(!valid_header(hdr,size))return 11;
    if(hdr!=prepared)return 34;
    hdr->flags&=~PREPARED;prepared=NULL;return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) reset_audio(void *h) {
    if(!active||(uintptr_t)h!=active)return 5;
    struct packet q={.op=RESET_AUDIO,.a=active},r;
    return audio_rpc(&q,&r);
}
static uint32_t __attribute__((ms_abi,noinline)) close_audio(void *h) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(prepared)return 33;
    struct packet q={.op=CLOSE_AUDIO,.a=active},r;
    uint32_t status=audio_rpc(&q,&r);
    if(!status){active=0;frame=0;}
    return status;
}
static int limit(int k,rlim_t v) {struct rlimit r={v,v};return setrlimit(k,&r);}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(root+IAT_##name,&fp,8); } while(0)
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t,void *);
int main(int argc,char **argv) {
    if(argc!=2)return 64;
    unsigned mode;
    if(!strcmp(argv[1],"normal"))mode=0;
    else if(!strcmp(argv[1],"trap"))mode=1;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||sysconf(_SC_PAGESIZE)!=4096)return 70;
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    arena=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED||arena==MAP_FAILED)return 70;
    memcpy(root,fixture,sizeof fixture);
    PATCH(waveOutOpen,open_audio);
    PATCH(waveOutPrepareHeader,prepare_audio);
    PATCH(waveOutWrite,write_audio);
    PATCH(waveOutUnprepareHeader,unprepare_audio);
    PATCH(waveOutReset,reset_audio);
    PATCH(waveOutClose,close_audio);
    if(mprotect(root,sizeof fixture,PROT_READ)||mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC))return 70;
    if(install_policy())return 75;
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    uint64_t result=entry(mode,arena);
    struct packet q={.op=DONE,.a=result},r;
    _exit(!broken&&result==42&&!audio_rpc(&q,&r)&&r.b==1?0:73);
}
