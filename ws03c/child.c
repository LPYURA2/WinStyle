/* Only a fixed, owned PE artifact. Not an arbitrary executable launcher. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <unistd.h>
#include "fixture.h"
#include "policy.h"

typedef uint32_t (__attribute__((ms_abi)) *api_fn)(void);
typedef uint64_t (__attribute__((ms_abi)) *entry_fn)(uint64_t);
static uint32_t saved_pid;
static unsigned calls;

static uint32_t __attribute__((ms_abi,noinline)) ws_GetCurrentProcessId(void) {
    ++calls;
    return saved_pid;
}

static int limit(int kind, rlim_t value) {
    struct rlimit r={value,value};
    return setrlimit(kind,&r);
}
static int denied(long value) { return value == -1 && errno == EPERM; }

static void finish(const char *msg, size_t size, int status) {
    if (syscall(SYS_write,1,msg,size)!=(long)size) _exit(74);
    _exit(status);
}

int main(int argc,char **argv) {
    if(argc!=2) return 64;
    int mode;
    if(!strcmp(argv[1],"guest")) mode=0;
    else if(!strcmp(argv[1],"files")) mode=1;
    else if(!strcmp(argv[1],"network")) mode=2;
    else if(!strcmp(argv[1],"memory")) mode=3;
    else if(!strcmp(argv[1],"fd")) mode=4;
    else if(!strcmp(argv[1],"pid")) mode=5;
    else if(!strcmp(argv[1],"x32")) mode=6;
    else return 64;
    if(limit(RLIMIT_CORE,0)||limit(RLIMIT_CPU,3)||
       limit(RLIMIT_AS,128u*1024u*1024u)||limit(RLIMIT_FSIZE,4096)) return 70;
    if(sysconf(_SC_PAGESIZE)!=4096) return 70;
    saved_pid=(uint32_t)getpid();
    _Static_assert(sizeof(api_fn)==8,"x64 pointer");
    _Static_assert(FIX_IAT+8<=sizeof fixture,"IAT bound");
    _Static_assert(FIX_ENTRY>=FIX_CODE && FIX_ENTRY<FIX_CODE+FIX_CODE_SIZE,"entry bound");
    _Static_assert(FIX_CODE+FIX_CODE_SIZE<=sizeof fixture,"code bound");

    unsigned char *p=mmap(NULL,sizeof fixture,PROT_READ|PROT_WRITE,
                          MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED) return 70;
    memcpy(p,fixture,sizeof fixture);
    api_fn api=ws_GetCurrentProcessId;
    memcpy(p+FIX_IAT,&api,sizeof api);
    if(mprotect(p,sizeof fixture,PROT_READ)||
       mprotect(p+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_EXEC)) return 70;
    entry_fn entry=(entry_fn)(p+FIX_ENTRY);

    /* Fail closed: no guest execution when policy installation fails. */
    if(install_policy()) return 75;

    int ok=0;
    switch(mode) {
        case 0: {
            uint64_t value=entry(7);
            ok=(value==(uint64_t)saved_pid+7 && calls==1);
            break;
        }
        case 1: ok=denied(syscall(SYS_openat,AT_FDCWD,"/dev/null",O_RDONLY,0)); break;
        case 2: ok=denied(syscall(SYS_socket,AF_UNIX,SOCK_STREAM,0)); break;
        case 3: ok=denied(syscall(SYS_mprotect,p+FIX_CODE,FIX_CODE_SIZE,PROT_READ|PROT_WRITE)); break;
        case 4: ok=denied(syscall(SYS_write,2,"",0)); break;
        case 5: ok=denied(syscall(SYS_getpid)); break;
        case 6: ok=denied(syscall(0x40000000u|SYS_getpid)); break;
        default: _exit(64);
    }
    /* No further allocations or cleanup syscalls; the kernel reclaims on exit. */
    if(ok) finish("PASS\n",5,0);
    finish("FAIL\n",5,73);
    return 73;
}
