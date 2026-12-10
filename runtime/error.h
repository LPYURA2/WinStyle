#ifndef WS_RUNTIME_ERROR_H
#define WS_RUNTIME_ERROR_H
static _Thread_local uint32_t last_error;
static uint32_t __attribute__((ms_abi,noinline)) get_last_error(void) {return last_error;}
static void __attribute__((ms_abi,noinline,unused)) set_last_error(uint32_t value) {last_error=value;}
#endif
