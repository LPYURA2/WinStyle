/* Only exit and exact fixed DLL code-page NONE/RX toggles. Trusted fixture only. */
#ifndef WS04D_POLICY_H
#define WS04D_POLICY_H
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#define DENY BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM)
#define ALLOW BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW)
#define LOAD(off) BPF_STMT(BPF_LD|BPF_W|BPF_ABS,(off))
#define EQ(v) BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(v),1,0),DENY
#define ARGLO(n) offsetof(struct seccomp_data,args[n])
#define ARGHI(n) (ARGLO(n)+4)
static int install_policy(uintptr_t code) {
    struct sock_filter filter[]={
        LOAD(offsetof(struct seccomp_data,arch)),
        BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,AUDIT_ARCH_X86_64,1,0),
        BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
        LOAD(offsetof(struct seccomp_data,nr)),
        BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,0x40000000u,0,1),DENY,
        BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,SYS_exit,0,1),ALLOW,
        BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,SYS_exit_group,0,1),ALLOW,
        EQ(SYS_mprotect),
        LOAD(ARGHI(0)),EQ((uint32_t)(code>>32)),
        LOAD(ARGLO(0)),EQ((uint32_t)code),
        LOAD(ARGHI(1)),EQ(0),
        LOAD(ARGLO(1)),EQ(4096),
        LOAD(ARGHI(2)),EQ(0),
        LOAD(ARGLO(2)),
        BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,0,0,1),ALLOW,
        BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,5,0,1),ALLOW,
        DENY
    };
    struct sock_fprog prog={.len=(unsigned short)(sizeof filter/sizeof filter[0]),.filter=filter};
    if(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)) return -1;
    return prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&prog);
}
#endif
