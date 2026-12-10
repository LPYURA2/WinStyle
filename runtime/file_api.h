/* Shared restricted file API; include after transport and arena helpers. */
static int path_copy(unsigned char *dst,const char *s) {
    uintptr_t x=(uintptr_t)s,b=(uintptr_t)root;
    if(x<b||x-b>=sizeof fixture) return 0;
    for(size_t i=0;i<CAP&&i<sizeof fixture-(x-b);i++) {
        unsigned char c=(unsigned char)s[i];
        if(c>127) return 0;
        dst[i]=c;
        if(!c) return i>0;
    }
    return 0;
}
static void * __attribute__((ms_abi,noinline)) create_file(const char *path,uint32_t access,uint32_t share,void *sa,uint32_t disposition,uint32_t flags,void *template) {
    struct packet q={.op=OPEN},r;
    if(!access||(access&~0xc0000000u)||share||sa||template||flags!=128||
       (disposition!=1&&disposition!=3)||!path_copy(q.data,path)) {last_error=87;return BAD;}
    q.a=((access&0x80000000u)?1u:0u)|((access&0x40000000u)?2u:0u);
    q.b=disposition==1;
    if(!rpc(&q,&r)||!r.b||r.b==UINT64_MAX) return BAD;
    return (void *)(uintptr_t)r.b;
}
static int path_copy_w(unsigned char *dst,const uint16_t *s) {
    uintptr_t x=(uintptr_t)s,b=(uintptr_t)root;
    if(x<b||x-b>=sizeof fixture||x%2) return 0;
    for(size_t i=0;i+2<=CAP&&i+2<=sizeof fixture-(x-b);i+=2) {
        uint16_t c;
        memcpy(&c,(const unsigned char *)s+i,2);
        dst[i]=(unsigned char)c;dst[i+1]=(unsigned char)(c>>8);
        if(!c) return i>0;
        if(c>=0xd800&&c<=0xdbff) {
            uint16_t next;
            if(i+4>CAP||i+4>sizeof fixture-(x-b)) return 0;
            memcpy(&next,(const unsigned char *)s+i+2,2);
            if(next<0xdc00||next>0xdfff) return 0;
            dst[i+2]=(unsigned char)next;dst[i+3]=(unsigned char)(next>>8);
            i+=2;
        } else if(c>=0xdc00&&c<=0xdfff) return 0;
    }
    return 0;
}
static void * __attribute__((ms_abi,noinline)) create_file_w(const uint16_t *path,uint32_t access,uint32_t share,void *sa,uint32_t disposition,uint32_t flags,void *template) {
    struct packet q={.op=OPEN_W},r;
    if(!access||(access&~0xc0000000u)||share||sa||template||flags!=128||
       (disposition!=1&&disposition!=3)||!path_copy_w(q.data,path)) {last_error=87;return BAD;}
    q.a=((access&0x80000000u)?1u:0u)|((access&0x40000000u)?2u:0u);
    q.b=disposition==1;
    if(!rpc(&q,&r)||!r.b||r.b==UINT64_MAX) return BAD;
    return (void *)(uintptr_t)r.b;
}
static int __attribute__((ms_abi,noinline)) read_file(void *h,void *buf,uint32_t n,uint32_t *out,void *overlap) {
    struct packet q={.op=READ_FILE,.a=(uintptr_t)h,.b=n},r;
    if(overlap||n>CAP||!range(buf,n)||!out_ok(out)) {last_error=87;return 0;}
    *out=0;
    if(!rpc(&q,&r)||r.b>n) return 0;
    memcpy(buf,r.data,(size_t)r.b);*out=(uint32_t)r.b;return 1;
}
static int __attribute__((ms_abi,noinline)) write_file(void *h,const void *buf,uint32_t n,uint32_t *out,void *overlap) {
    struct packet q={.op=WRITE_FILE,.a=(uintptr_t)h,.b=n},r;
    if(overlap||n>CAP||!range(buf,n)||!out_ok(out)) {last_error=87;return 0;}
    memcpy(q.data,buf,n);*out=0;
    if(!rpc(&q,&r)||r.b>n) return 0;
    *out=(uint32_t)r.b;return 1;
}
static int __attribute__((ms_abi,noinline)) close_file(void *h) {
    struct packet q={.op=CLOSE_FILE,.a=(uintptr_t)h},r;
    return rpc(&q,&r)&&r.b==1;
}
static int __attribute__((ms_abi,noinline)) sync_file(void *h) {
    struct packet q={.op=SYNC_FILE,.a=(uintptr_t)h},r;
    return rpc(&q,&r)&&r.b==1;
}
static int __attribute__((ms_abi,noinline)) seek_file(void *h,int64_t offset,int64_t *out,uint32_t method) {
    struct packet q={.op=SEEK_FILE,.a=(uintptr_t)h,.b=(uint64_t)offset},r;
    if(offset<0||method||(out&&(!range(out,8)||(uintptr_t)out%8))) {last_error=87;return 0;}
    if(!rpc(&q,&r)||r.b!=(uint64_t)offset) return 0;
    if(out) *out=(int64_t)r.b;
    return 1;
}
