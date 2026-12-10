#ifndef WS_RUNTIME_EVENTS_H
#define WS_RUNTIME_EVENTS_H
#define MAGIC 0x32505357u
#define VERSION 2u
enum { CREATE=1, SET=2, RESET=3, WAIT=4, CLOSE=5, DONE=6 };
struct packet { uint32_t magic,version,op,seq; uint64_t arg0,arg1; };
_Static_assert(sizeof(struct packet)==32,"wire size");
static uint32_t seq;
static int broken;
static int transfer(long nr,int fd,void *buf,size_t size) {
    unsigned char *p=buf;
    while(size) {
        long n=syscall(nr,fd,p,size);
        if(n<0 && errno==EINTR) continue;
        if(n<=0 || (size_t)n>size) return -1;
        p+=n; size-=(size_t)n;
    }
    return 0;
}
static int rpc(uint32_t op,uint64_t a,uint64_t b,uint64_t *value) {
    if(broken || seq>=32) return -1;
    struct packet q={MAGIC,VERSION,op,++seq,a,b},r={0};
    if(transfer(SYS_write,1,&q,sizeof q) ||
       transfer(SYS_read,0,&r,sizeof r) ||
       r.magic!=MAGIC || r.version!=VERSION || r.op!=op || r.seq!=seq || r.arg0>1 ||
       (r.arg0 && r.arg1)) { broken=1;return -1; }
    if(r.arg0) return -1;
    *value=r.arg1;
    return 0;
}
static void * __attribute__((ms_abi,noinline)) create(void *sa,int manual,int initial,const unsigned short *name) {
    uint64_t v=0;
    if(sa || name || !manual || rpc(CREATE,initial!=0,0,&v) || !v) return 0;
    return (void *)(uintptr_t)v;
}
static int __attribute__((ms_abi,noinline)) set(void *h) {
    uint64_t v=0; return rpc(SET,(uintptr_t)h,0,&v)==0 && v==1;
}
static int __attribute__((ms_abi,noinline)) reset(void *h) {
    uint64_t v=0; return rpc(RESET,(uintptr_t)h,0,&v)==0 && v==1;
}
static uint32_t __attribute__((ms_abi,noinline)) wait0(void *h,uint32_t ms) {
    uint64_t v=0;
    if(ms || rpc(WAIT,(uintptr_t)h,0,&v) || (v!=0 && v!=258)) return UINT32_MAX;
    return (uint32_t)v;
}
static int __attribute__((ms_abi,noinline)) close_handle(void *h) {
    uint64_t v=0;return rpc(CLOSE,(uintptr_t)h,0,&v)==0 && v==1;
}
#endif
