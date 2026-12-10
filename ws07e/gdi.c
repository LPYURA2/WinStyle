__declspec(dllexport) unsigned long SetPixel(void *dc,int x,int y,unsigned long color) {(void)dc;(void)x;(void)y;(void)color;return 0;}

__declspec(dllexport) int SetDIBitsToDevice(void *dc,int x,int y,unsigned long w,unsigned long h,int sx,int sy,unsigned long start,unsigned long lines,const void *bits,const void *info,unsigned long usage) {(void)dc;(void)x;(void)y;(void)w;(void)h;(void)sx;(void)sy;(void)start;(void)lines;(void)bits;(void)info;(void)usage;return 0;}
