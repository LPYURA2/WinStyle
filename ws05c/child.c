/* Fixed own DLL lifecycle fixtures only. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <unistd.h>
#include "policy.h"
#include "../runtime/mapper.h"
#include "linked.h"
typedef int (__attribute__((ms_abi)) *dll_fn)(void *,uint32_t,void *);
typedef int (__attribute__((ms_abi)) *entry_fn)(void);
static int limit(int k,rlim_t v) {struct rlimit r={v,v};return setrlimit(k,&r);}
int main(int argc,char **argv) {
    if(argc!=2) return 64;
    int fail=!strcmp(argv[1],"fail");
    if(!fail && strcmp(argv[1],"normal")) return 64;
    const struct image *images=fail?fail_images:normal_images;
    const uintptr_t *entries=fail?fail_entries:normal_entries;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||limit(RLIMIT_AS,128u*1024u*1024u)||
       sysconf(_SC_PAGESIZE)!=4096) return 70;
    for(unsigned i=0;i<3;i++) if(map_image(images+i)) return 71;
    if(install_policy()) return 75;
    entry_fn entry=(entry_fn)entries[2];
    unsigned attached=0;
    for(;attached<2;attached++) {
        dll_fn init=(dll_fn)entries[attached];
        if(!init((void *)images[attached].base,1,NULL)) break;
    }
    int success=attached==2;
    int ok=success==!fail;
    if(success && entry()!=42) ok=0;
    /* Only successfully attached DLLs detach, in reverse order. */
    while(attached) {
        --attached;
        dll_fn init=(dll_fn)entries[attached];
        if(!init((void *)images[attached].base,0,NULL)) ok=0;
    }
    /* Test-only observer, not a second application launch. */
    if(entry()!=0) ok=0;
    _exit(ok?0:73);
}
