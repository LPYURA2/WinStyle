#ifndef WS_RUNTIME_MEMORY_H
#define WS_RUNTIME_MEMORY_H
#define PAGE 4096u
#define GRAN 65536u
#define ARENA 262144u
#define SLOTS 4u
#define ALLOC 0x3000u
#define RELEASE 0x8000u
#define RW 4u
#define RO 2u
#define NA 1u
static uintptr_t arena;
static uint32_t state[SLOTS]; /* zero = free, otherwise Windows protection */

static int native_prot(uint32_t p) {
    if(p==NA) return PROT_NONE;
    if(p==RO) return PROT_READ;
    if(p==RW) return PROT_READ|PROT_WRITE;
    return -1;
}
static void *slot(unsigned i) {return (void *)(arena+i*GRAN);}
static int find(void *p) {
    uintptr_t x=(uintptr_t)p;
    if(x<arena || x-arena>=ARENA || (x-arena)%GRAN) return -1;
    return (int)((x-arena)/GRAN);
}
static int change(void *p,int prot) {return (int)syscall(SYS_mprotect,p,PAGE,prot);}
static void * __attribute__((ms_abi,noinline)) alloc(void *addr,uint64_t size,uint32_t kind,uint32_t prot) {
    int np=native_prot(prot);
    if(addr || !size || size>PAGE || kind!=ALLOC || np<0) return 0;
    for(unsigned i=0;i<SLOTS;i++) if(!state[i]) {
        void *p=slot(i);
        if(change(p,PROT_READ|PROT_WRITE)) return 0;
        memset(p,0,PAGE);
        if(change(p,np)) _exit(70);
        state[i]=prot;
        return p;
    }
    return 0;
}
static int __attribute__((ms_abi,noinline)) mem_release(void *addr,uint64_t size,uint32_t kind) {
    int i=find(addr);
    if(i<0||!state[i]||size||kind!=RELEASE) return 0;
    if(change(addr,PROT_NONE)) return 0;
    state[i]=0;
    return 1;
}
static int __attribute__((ms_abi,noinline)) protect(void *addr,uint64_t size,uint32_t prot,uint32_t *old) {
    int i=find(addr),np=native_prot(prot);
    if(i<0||!state[i]||!size||size>PAGE||np<0) return 0;
    uintptr_t x=(uintptr_t)old;
    int valid=0;
    for(unsigned j=0;j<SLOTS;j++) {
        uintptr_t b=(uintptr_t)slot(j);
        if((int)j!=i && state[j]==RW && x>=b && x-b<=PAGE-sizeof(uint32_t) && x%4==0) valid=1;
    }
    if(!valid) return 0;
    uint32_t previous=state[i];
    if(change(addr,np)) return 0;
    memcpy(old,&previous,sizeof previous);
    state[i]=prot;
    return 1;
}
#endif
