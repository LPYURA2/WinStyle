/* Fixed owned fixture. All file operations go to a separate broker. */
#define _GNU_SOURCE
#include <stdint.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"
#include "../runtime/error.h"
#define MAGIC 0x33505357u
#define VERSION 3u
#define CAP 256u
#define BAD ((void *)UINTPTR_MAX)
enum { OPEN=1,READ_FILE,WRITE_FILE,CLOSE_FILE,SYNC_FILE,SEEK_FILE,DONE,OPEN_W };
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
static int rpc(struct packet *q,struct packet *r) {
    if(broken||seq>=64) {last_error=31;return 0;}
    q->magic=MAGIC;q->version=VERSION;q->seq=++seq;
    memset(r,0,sizeof *r);
    if(transfer(SYS_write,1,q,sizeof *q)||transfer(SYS_read,0,r,sizeof *r)||
       r->magic!=MAGIC||r->version!=VERSION||r->op!=q->op||r->seq!=seq||r->a>65535) {
        broken=1;last_error=31;return 0;
    }
    if(r->a) {last_error=(uint32_t)r->a;return 0;}
    return 1;
}
static int range(const void *p,size_t n) {
    uintptr_t x=(uintptr_t)p,b=(uintptr_t)arena;
    return x>=b&&x-b<=4096&&n<=4096-(x-b);
}
static int out_ok(uint32_t *p) {return range(p,4)&&!((uintptr_t)p%4);}
static int path_copy(unsigned char *dst,const char *s) {
    uintptr_t x=(uintptr_t)s,b=(uintptr_t)root;
    if(x<b||x-b>=sizeof fixture) return 0;
    for(size_t i=0;i<CAP&&i<sizeof fixture-(x-b);i++) {
        unsigned char c=(unsigned char)s[i];
        if(c>127) return 0;
        dst[i]=c;
        if(!c) return i>0;
    }
    return 0;
}
static void * __attribute__((ms_abi,noinline)) create_file(const char *path,uint32_t access,uint32_t share,void *sa,uint32_t disposition,uint32_t flags,void *template) {
    struct packet q={.op=OPEN},r;
    if(!access||(access&~0xc0000000u)||share||sa||template||flags!=128||
       (disposition!=1&&disposition!=3)||!path_copy(q.data,path)) {last_error=87;return BAD;}
    q.a=((access&0x80000000u)?1u:0u)|((access&0x40000000u)?2u:0u);
    q.b=disposition==1;
    if(!rpc(&q,&r)||!r.b||r.b==UINT64_MAX) return BAD;
    return (void *)(uintptr_t)r.b;
}
static int path_copy_w(unsigned char *dst,const uint16_t *s) {
    uintptr_t x=(uintptr_t)s,b=(uintptr_t)root;
    if(x<b||x-b>=sizeof fixture||x%2) return 0;
    for(size_t i=0;i+2<=CAP&&i+2<=sizeof fixture-(x-b);i+=2) {
        uint16_t c;
        memcpy(&c,(const unsigned char *)s+i,2);
        dst[i]=(unsigned char)c;dst[i+1]=(unsigned char)(c>>8);
        if(!c) return i>0;
        if(c>=0xd800&&c<=0xdbff) {
            uint16_t next;
            if(i+4>CAP||i+4>sizeof fixture-(x-b)) return 0;
            memcpy(&next,(const unsigned char *)s+i+2,2);
            if(next<0xdc00||next>0xdfff) return 0;
            dst[i+2]=(unsigned char)next;dst[i+3]=(unsigned char)(next>>8);
            i+=2;
        } else if(c>=0xdc00&&c<=0xdfff) return 0;
    }
    return 0;
}
static void * __attribute__((ms_abi,noinline)) create_file_w(const uint16_t *path,uint32_t access,uint32_t share,void *sa,uint32_t disposition,uint32_t flags,void *template) {
    struct packet q={.op=OPEN_W},r;
    if(!access||(access&~0xc0000000u)||share||sa||template||flags!=128||
       (disposition!=1&&disposition!=3)||!path_copy_w(q.data,path)) {last_error=87;return BAD;}
    q.a=((access&0x80000000u)?1u:0u)|((access&0x40000000u)?2u:0u);
    q.b=disposition==1;
    if(!rpc(&q,&r)||!r.b||r.b==UINT64_MAX) return BAD;
    return (void *)(uintptr_t)r.b;
}
static int __attribute__((ms_abi,noinline)) read_file(void *h,void *buf,uint32_t n,uint32_t *out,void *overlap) {
    struct packet q={.op=READ_FILE,.a=(uintptr_t)h,.b=n},r;
    if(overlap||n>CAP||!range(buf,n)||!out_ok(out)) {last_error=87;return 0;}
    *out=0;
    if(!rpc(&q,&r)||r.b>n) return 0;
    memcpy(buf,r.data,(size_t)r.b);*out=(uint32_t)r.b;return 1;
}
static int __attribute__((ms_abi,noinline)) write_file(void *h,const void *buf,uint32_t n,uint32_t *out,void *overlap) {
    struct packet q={.op=WRITE_FILE,.a=(uintptr_t)h,.b=n},r;
    if(overlap||n>CAP||!range(buf,n)||!out_ok(out)) {last_error=87;return 0;}
    memcpy(q.data,buf,n);*out=0;
    if(!rpc(&q,&r)||r.b>n) return 0;
    *out=(uint32_t)r.b;return 1;
}
static int __attribute__((ms_abi,noinline)) close_file(void *h) {
    struct packet q={.op=CLOSE_FILE,.a=(uintptr_t)h},r;
    return rpc(&q,&r)&&r.b==1;
}
static int __attribute__((ms_abi,noinline)) sync_file(void *h) {
    struct packet q={.op=SYNC_FILE,.a=(uintptr_t)h},r;
    return rpc(&q,&r)&&r.b==1;
}
static int __attribute__((ms_abi,noinline)) seek_file(void *h,int64_t offset,int64_t *out,uint32_t method) {
    struct packet q={.op=SEEK_FILE,.a=(uintptr_t)h,.b=(uint64_t)offset},r;
    if(offset<0||method||(out&&(!range(out,8)||(uintptr_t)out%8))) {last_error=87;return 0;}
    if(!rpc(&q,&r)||r.b!=(uint64_t)offset) return 0;
    if(out) *out=(int64_t)r.b;
    return 1;
}
static int limit(int k,rlim_t v) {struct rlimit r={v,v};return setrlimit(k,&r);}
#define PATCH(name,fn) do { __typeof__(&(fn)) fp=&(fn); \
    _Static_assert(sizeof fp==8,"x64 pointer"); \
    _Static_assert(IAT_##name+8<=sizeof fixture,"IAT bound"); \
    memcpy(root+IAT_##name,&fp,8); } while(0)
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t,void *);
int main(int argc,char **argv) {
    if(argc!=2) return 64;
    unsigned mode;
    if(!strcmp(argv[1],"normal")) mode=0;
    else if(!strcmp(argv[1],"trap")) mode=1;
    else if(!strcmp(argv[1],"policy")) mode=2;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       sysconf(_SC_PAGESIZE)!=4096) return 70;
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    arena=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED||arena==MAP_FAILED) return 70;
    memcpy(root,fixture,sizeof fixture);
    PATCH(CreateFileA,create_file);
    PATCH(CreateFileW,create_file_w);
    PATCH(ReadFile,read_file);
    PATCH(WriteFile,write_file);
    PATCH(CloseHandle,close_file);
    PATCH(FlushFileBuffers,sync_file);
    PATCH(SetFilePointerEx,seek_file);
    PATCH(GetLastError,get_last_error);
    if(mprotect(root,sizeof fixture,PROT_READ)||mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    if(install_policy()) return 75;
    if(mode==2) {
        if(syscall(SYS_openat,-100,"/dev/null",0)!=-1||errno!=EPERM) _exit(76);
        if(syscall(SYS_mprotect,root+FIX_CODE,4096,PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(77);
        _exit(0);
    }
    uint64_t result=entry(mode,arena);
    struct packet q={.op=DONE,.a=result},r;
    _exit(!broken&&result==42&&rpc(&q,&r)&&r.b==1?0:73);
}
