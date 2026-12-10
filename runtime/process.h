/* Synthetic context of the single trusted fixture thread. No PEB/TEB yet. */
#ifndef WS_RUNTIME_PROCESS_H
#define WS_RUNTIME_PROCESS_H
static uint32_t last_error;
static const uint16_t image_path[]={67,58,92,87,105,110,83,116,121,108,101,92,102,105,120,116,117,114,101,46,101,120,101,0};
static const uint16_t cmdline[]={34,67,58,92,87,105,110,83,116,121,108,101,92,102,105,120,116,117,114,101,46,101,120,101,34,32,45,45,116,101,115,116,0};
static uint32_t __attribute__((ms_abi,noinline)) get_last_error(void) {return last_error;}
static void __attribute__((ms_abi,noinline)) set_last_error(uint32_t value) {last_error=value;}
static const uint16_t * __attribute__((ms_abi,noinline)) command_line(void) {return cmdline;}
static void * __attribute__((ms_abi,noinline)) module_handle(const uint16_t *name) {
    if(name) {last_error=126;return NULL;}
    return root;
}
static int writable(uint16_t *buf,uint32_t count) {
    uintptr_t x=(uintptr_t)buf;
    if(!count||count>PAGE/2||x%2) return 0;
    for(unsigned i=0;i<SLOTS;i++) {
        uintptr_t b=(uintptr_t)slot(i);
        if(state[i]==RW && x>=b && x-b<=PAGE-2u*count) return 1;
    }
    return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) module_filename(void *h,uint16_t *buf,uint32_t count) {
    if(h && h!=root) {last_error=6;return 0;}
    if(!count) {last_error=122;return 0;}
    if(!writable(buf,count)) {last_error=87;return 0;}
    const uint32_t length=(uint32_t)(sizeof image_path/sizeof image_path[0]-1);
    uint32_t copy=count<=length?count-1:length;
    memcpy(buf,image_path,(size_t)copy*sizeof *buf);
    buf[copy]=0;
    if(count<=length) {last_error=122;return count;}
    return length;
}
#endif
