#ifndef WS_RUNTIME_DLL_H
#define WS_RUNTIME_DLL_H
static unsigned char *root,*dll;
static unsigned refs;
static int match(const char *input,const char *expected,int fold) {
    uintptr_t x=(uintptr_t)input,base=(uintptr_t)root;
    size_t n=strlen(expected)+1;
    if(x<base||x-base>sizeof fixture||n>sizeof fixture-(x-base)) return 0;
    for(size_t j=0;j<n;j++) {
        unsigned char a=input[j],b=expected[j];
        if(fold && a>='A'&&a<='Z') a=(unsigned char)(a+('a'-'A'));
        if(a!=b) return 0;
    }
    return 1;
}
static int toggle(int prot) {return (int)syscall(SYS_mprotect,dll+DLL_CODE,4096,prot);}
static void * __attribute__((ms_abi,noinline)) load(const char *name) {
    if(!match(name,"dependency.dll",1)||refs>=32) return 0;
    if(!refs && toggle(PROT_READ|PROT_EXEC)) return 0;
    ++refs;
    return dll;
}
static void * __attribute__((ms_abi,noinline)) proc(void *h,const char *name) {
    if(h!=dll||!refs) return 0;
    if((uintptr_t)name==1 || match(name,"demo",0)) return dll+DLL_EXPORT;
    return 0;
}
static int __attribute__((ms_abi,noinline)) dll_release(void *h) {
    if(h!=dll||!refs) return 0;
    if(refs==1 && toggle(PROT_NONE)) return 0;
    --refs;
    return 1;
}
#endif
