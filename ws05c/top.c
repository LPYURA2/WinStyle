__declspec(dllimport) int leaf_state(void);
static volatile int state;
int attach(void *base,unsigned long reason,void *reserved) {
    (void)base;(void)reserved;
    if(reason==1) {
        if(leaf_state()!=10 || state) return 0;
#ifdef FAIL_ATTACH
        return 0;
#else
        state=32;
#endif
    }
    if(reason==0) state=leaf_state()==10?0:100;
    return 1;
}
__declspec(dllexport) int total(void) {return state+leaf_state();}
