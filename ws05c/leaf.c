static volatile int state;
int attach(void *base,unsigned long reason,void *reserved) {
    (void)base;(void)reserved;
    if(reason==1) {if(state) return 0;state=10;}
    if(reason==0) state=0;
    return 1;
}
__declspec(dllexport) int leaf_state(void) {return state;}
