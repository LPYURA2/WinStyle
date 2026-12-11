/* Shared restricted WINMM implementation. */
typedef struct __attribute__((packed)) {uint16_t tag,channels;uint32_t rate,average;uint16_t align,bits,extra;} Format;
typedef struct {unsigned char *data;uint32_t length,recorded;uint64_t user;uint32_t flags,loops;void *next;uint64_t reserved;} Header;
_Static_assert(sizeof(Format)==18,"WAVEFORMATEX");
_Static_assert(sizeof(Header)==48,"WAVEHDR");
static uint64_t active;
static uint32_t frame;
static Header *prepared;
#define PREPARED 2u
#define COMPLETE 1u
static int audio_aligned(void *p,size_t n,size_t a){return range(p,n)&&!((uintptr_t)p%a);}
static int valid_header(Header *h,uint32_t size) {
    return size==sizeof *h&&audio_aligned(h,sizeof *h,8);
}
static uint32_t __attribute__((ms_abi,noinline)) open_audio(void **out,uint32_t device,const Format *fmt,uint64_t callback,uint64_t instance,uint32_t flags) {
    if(!audio_aligned(out,8,8)||!range(fmt,sizeof *fmt)||callback||instance||flags)return 11;
    if(device!=UINT32_MAX)return 2;
    if(active)return 4;
    Format f;memcpy(&f,fmt,sizeof f);
    if(f.tag!=1||(f.channels!=1&&f.channels!=2)||(f.rate!=22050&&f.rate!=44100&&f.rate!=48000)||f.bits!=16||f.align!=f.channels*2||f.average!=f.rate*f.align||f.extra)return 32;
    struct packet q={.op=OPEN_AUDIO,.a=f.rate,.b=f.channels},r;
    uint32_t status=audio_rpc(&q,&r);
    if(status)return status;
    if(!r.b)return 1;
    active=r.b;frame=f.align;*out=(void *)(uintptr_t)active;return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) prepare_audio(void *h,Header *hdr,uint32_t size) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(!valid_header(hdr,size)||hdr->recorded||hdr->loops||hdr->next||hdr->reserved||!hdr->length||hdr->length>CAP||hdr->length%frame||!range(hdr->data,hdr->length))return 11;
    uintptr_t x=(uintptr_t)hdr,y=(uintptr_t)hdr->data;
    if(x<y+hdr->length&&y<x+sizeof *hdr)return 11;
    if(prepared==hdr&&hdr->flags==PREPARED)return 0;
    if(prepared||hdr->flags)return 11;
    prepared=hdr;hdr->flags=PREPARED;return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) write_audio(void *h,Header *hdr,uint32_t size) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(!valid_header(hdr,size))return 11;
    if(hdr!=prepared||!(hdr->flags&PREPARED))return 34;
    if((hdr->flags&~(PREPARED|COMPLETE))||!hdr->length||hdr->length>CAP||hdr->length%frame||!range(hdr->data,hdr->length))return 11;
    uintptr_t x=(uintptr_t)hdr,y=(uintptr_t)hdr->data;
    if(x<y+hdr->length&&y<x+sizeof *hdr)return 11;
    struct packet q={.op=WRITE_AUDIO,.a=active,.b=hdr->length},r;
    memcpy(q.data,hdr->data,hdr->length);
    uint32_t status=audio_rpc(&q,&r);
    if(!status){if(r.b!=hdr->length)return 1;hdr->flags=PREPARED|COMPLETE;}
    return status;
}
static uint32_t __attribute__((ms_abi,noinline)) unprepare_audio(void *h,Header *hdr,uint32_t size) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(!valid_header(hdr,size))return 11;
    if(hdr!=prepared)return 34;
    hdr->flags&=~PREPARED;prepared=NULL;return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) reset_audio(void *h) {
    if(!active||(uintptr_t)h!=active)return 5;
    struct packet q={.op=RESET_AUDIO,.a=active},r;
    return audio_rpc(&q,&r);
}
static uint32_t __attribute__((ms_abi,noinline)) close_audio(void *h) {
    if(!active||(uintptr_t)h!=active)return 5;
    if(prepared)return 33;
    struct packet q={.op=CLOSE_AUDIO,.a=active},r;
    uint32_t status=audio_rpc(&q,&r);
    if(!status){active=0;frame=0;}
    return status;
}
