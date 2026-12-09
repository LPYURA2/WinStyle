/* Fixed, own build-time linked PE images only. No external executable input. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "policy.h"

struct section { size_t offset,length; int protection; };
struct image {
    uintptr_t base;
    size_t size;
    const unsigned char *data;
    const struct section *sections;
    size_t nsections;
};
struct scenario {const struct image *images;size_t count;uintptr_t entry;int expected;};
#include "linked.h"
typedef int (__attribute__((ms_abi)) *entry_fn)(void);

static int limit(int kind,rlim_t v) {
    struct rlimit r={v,v};return setrlimit(kind,&r);
}
static void *reserve_exact(uintptr_t base,size_t size) {
    void *p=mmap((void *)base,size,PROT_READ|PROT_WRITE,
                 MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
    if(p==MAP_FAILED) return NULL;
    if((uintptr_t)p!=base) {munmap(p,size);return NULL;}
    return p;
}
static int map_image(const struct image *i) {
    unsigned char *p=reserve_exact(i->base,i->size);
    if(!p) return -1;
    memcpy(p,i->data,i->size);
    if(mprotect(p,i->size,PROT_NONE)||mprotect(p,4096,PROT_READ)) return -1;
    for(size_t j=0;j<i->nsections;j++) {
        const struct section *s=i->sections+j;
        if(!s->length||s->offset%4096||s->length%4096||s->offset>i->size||
           s->length>i->size-s->offset||(s->protection&~7)||
           (s->protection&6)==6) return -1;
        if(mprotect(p+s->offset,s->length,s->protection)) return -1;
    }
    return 0;
}
int main(int argc,char **argv) {
    if(argc!=2) return 64;
    const struct scenario *s;
    int collision=0,policy=0;
    if(!strcmp(argv[1],"direct")) s=&direct_case;
    else if(!strcmp(argv[1],"graph")) s=&graph_case;
    else if(!strcmp(argv[1],"ring")) s=&ring_case;
    else if(!strcmp(argv[1],"collision")) {s=&direct_case;collision=1;}
    else if(!strcmp(argv[1],"policy")) {s=&graph_case;policy=1;}
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       limit(RLIMIT_FSIZE,4096)||sysconf(_SC_PAGESIZE)!=4096) return 70;
    volatile unsigned char *guard=NULL;
    if(collision) {
        guard=reserve_exact(s->images[0].base,s->images[0].size);
        if(!guard) return 70;
        guard[0]=0x5a;
    }
    for(size_t j=0;j<s->count;j++) {
        if(map_image(s->images+j)) {
            if(collision && j==0 && guard[0]==0x5a) return 0;
            return 71;
        }
    }
    if(collision) return 72;
    if(install_policy()) return 75;
    if(policy) {
        if(syscall(SYS_mprotect,(void *)s->images[0].base,4096,PROT_READ|PROT_WRITE)!=-1||errno!=EPERM) _exit(76);
        if(syscall(SYS_getpid)!=-1||errno!=EPERM) _exit(77);
    }
    entry_fn entry=(entry_fn)s->entry;
    int result=entry();
    _exit(result==s->expected?0:73);
}
