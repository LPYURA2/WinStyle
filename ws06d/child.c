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
enum { CREATE=20,OPEN,SET,QUERY,DELETE,CLOSE,DONE };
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
static uint32_t rpc(struct packet *q,struct packet *r) {
    if(broken||seq>=64) return 31;
    q->magic=MAGIC;q->version=VERSION;q->seq=++seq;
    memset(r,0,sizeof *r);
    if(transfer(SYS_write,1,q,sizeof *q)||transfer(SYS_read,0,r,sizeof *r)||
       r->magic!=MAGIC||r->version!=VERSION||r->op!=q->op||r->seq!=seq||r->a>65535) {
        broken=1;last_error=31;return 0;
    }
    return (uint32_t)r->a;
}
static int range(const void *p,size_t n) {
    uintptr_t x=(uintptr_t)p,b=(uintptr_t)arena;
    return x>=b&&x-b<=4096&&n<=4096-(x-b);
}

static int aligned(void *p,size_t n) {return range(p,n)&&!((uintptr_t)p%n);}
static int wide(unsigned char *dst,const uint16_t *s,size_t cap,int empty) {
    uintptr_t x=(uintptr_t)s,b=(uintptr_t)root;
    if(!s&&empty) return 1;
    if(x<b||x-b>=sizeof fixture||x%2) return 0;
    for(size_t i=0;i+2<=cap&&i+2<=sizeof fixture-(x-b);i+=2) {
        uint16_t c;memcpy(&c,(const unsigned char *)s+i,2);
        dst[i]=(unsigned char)c;dst[i+1]=(unsigned char)(c>>8);
        if(!c) return empty||i>0;
        if(c>=0xd800&&c<=0xdbff) {
            uint16_t d;
            if(i+4>cap||i+4>sizeof fixture-(x-b)) return 0;
            memcpy(&d,(const unsigned char *)s+i+2,2);
            if(d<0xdc00||d>0xdfff) return 0;
            dst[i+2]=(unsigned char)d;dst[i+3]=(unsigned char)(d>>8);i+=2;
        } else if(c>=0xdc00&&c<=0xdfff) return 0;
    }
    return 0;
}
static uint32_t open_key(uint32_t op,void *h,const uint16_t *key,uint32_t access,void **out) {
    struct packet q={.op=op,.a=access},r;
    if((uintptr_t)h!=UINT64_C(0xffffffff80000001)||!aligned(out,8)||
       (access!=1&&access!=3)||!wide(q.data,key,CAP,0)) return 87;
    *out=NULL;
    uint32_t status=rpc(&q,&r);
    if(!status) {*out=(void *)(uintptr_t)r.b;if(!r.b)return 31;}
    return status;
}
static uint32_t __attribute__((ms_abi,noinline)) create_key(void *h,const uint16_t *key,uint32_t reserved,void *class_name,uint32_t options,uint32_t access,void *sa,void **out,uint32_t *disp) {
    if(reserved||class_name||options||sa||disp)return 87;
    return open_key(CREATE,h,key,access,out);
}
static uint32_t __attribute__((ms_abi,noinline)) open_existing(void *h,const uint16_t *key,uint32_t options,uint32_t access,void **out) {
    if(options)return 87;
    return open_key(OPEN,h,key,access,out);
}
static uint32_t __attribute__((ms_abi,noinline)) set_value(void *h,const uint16_t *name,uint32_t reserved,uint32_t type,const void *data,uint32_t len) {
    struct packet q={.op=SET,.a=(uintptr_t)h,.b=((uint64_t)type<<32)|len},r;
    if(reserved||len>128||!range(data,len)||!wide(q.data,name,128,1))return 87;
    memcpy(q.data+128,data,len);return rpc(&q,&r);
}
static uint32_t __attribute__((ms_abi,noinline)) query_value(void *h,const uint16_t *name,void *reserved,uint32_t *type,void *data,uint32_t *size) {
    struct packet q={.op=QUERY,.a=(uintptr_t)h},r;
    if(reserved||!aligned(size,4)||(type&&!aligned(type,4))||!wide(q.data,name,CAP,1))return 87;
    uint32_t cap=*size;
    if(data&&!range(data,cap))return 87;
    uint32_t status=rpc(&q,&r);
    if(status)return status;
    uint32_t len=(uint32_t)r.b,kind=(uint32_t)(r.b>>32);
    if(len>CAP)return 31;
    *size=len;if(type)*type=kind;
    if(!data)return 0;
    if(cap<len)return 234;
    memcpy(data,r.data,len);return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) delete_value(void *h,const uint16_t *name) {
    struct packet q={.op=DELETE,.a=(uintptr_t)h},r;
    if(!wide(q.data,name,CAP,1))return 87;
    return rpc(&q,&r);
}
static uint32_t __attribute__((ms_abi,noinline)) close_key(void *h) {
    struct packet q={.op=CLOSE,.a=(uintptr_t)h},r;
    return rpc(&q,&r);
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
    if(!strcmp(argv[1],"write"))mode=0;
    else if(!strcmp(argv[1],"read"))mode=1;
    else if(!strcmp(argv[1],"trap"))mode=2;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||sysconf(_SC_PAGESIZE)!=4096)return 70;
    root=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    arena=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(root==MAP_FAILED||arena==MAP_FAILED)return 70;
    memcpy(root,fixture,sizeof fixture);
    PATCH(RegCreateKeyExW,create_key);
    PATCH(RegOpenKeyExW,open_existing);
    PATCH(RegSetValueExW,set_value);
    PATCH(RegQueryValueExW,query_value);
    PATCH(RegDeleteValueW,delete_value);
    PATCH(RegCloseKey,close_key);
    if(mprotect(root,sizeof fixture,PROT_READ)||mprotect(root+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC))return 70;
    if(install_policy())return 75;
    entry_fn entry=(entry_fn)(root+FIX_ENTRY);
    uint64_t result=entry(mode,arena);
    struct packet q={.op=DONE,.a=result},r;
    _exit(!broken&&result==42&&!rpc(&q,&r)&&r.b==1?0:73);
}
