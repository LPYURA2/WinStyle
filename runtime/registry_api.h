/* Shared restricted registry API; include after transport and arena helpers. */
static int aligned(void *p,size_t n) {return range(p,n)&&!((uintptr_t)p%n);}
static int wide(unsigned char *dst,const uint16_t *s,size_t cap,int empty) {
    uintptr_t x=(uintptr_t)s,b=(uintptr_t)root;
    if(!s&&empty) return 1;
    if(x<b||x-b>=sizeof fixture||x%2) return 0;
    for(size_t i=0;i+2<=cap&&i+2<=sizeof fixture-(x-b);i+=2) {
        uint16_t c;memcpy(&c,(const unsigned char *)s+i,2);
        dst[i]=(unsigned char)c;dst[i+1]=(unsigned char)(c>>8);
        if(!c) return empty||i>0;
        if(c>=0xd800&&c<=0xdbff) {
            uint16_t d;
            if(i+4>cap||i+4>sizeof fixture-(x-b)) return 0;
            memcpy(&d,(const unsigned char *)s+i+2,2);
            if(d<0xdc00||d>0xdfff) return 0;
            dst[i+2]=(unsigned char)d;dst[i+3]=(unsigned char)(d>>8);i+=2;
        } else if(c>=0xdc00&&c<=0xdfff) return 0;
    }
    return 0;
}
static uint32_t open_key(uint32_t op,void *h,const uint16_t *key,uint32_t access,void **out) {
    struct packet q={.op=op,.a=access},r;
    if((uintptr_t)h!=UINT64_C(0xffffffff80000001)||!aligned(out,8)||
       (access!=1&&access!=3)||!wide(q.data,key,CAP,0)) return 87;
    *out=NULL;
    uint32_t status=registry_rpc(&q,&r);
    if(!status) {*out=(void *)(uintptr_t)r.b;if(!r.b)return 31;}
    return status;
}
static uint32_t __attribute__((ms_abi,noinline)) create_key(void *h,const uint16_t *key,uint32_t reserved,void *class_name,uint32_t options,uint32_t access,void *sa,void **out,uint32_t *disp) {
    if(reserved||class_name||options||sa||disp)return 87;
    return open_key(REG_CREATE,h,key,access,out);
}
static uint32_t __attribute__((ms_abi,noinline)) open_existing(void *h,const uint16_t *key,uint32_t options,uint32_t access,void **out) {
    if(options)return 87;
    return open_key(REG_OPEN,h,key,access,out);
}
static uint32_t __attribute__((ms_abi,noinline)) set_value(void *h,const uint16_t *name,uint32_t reserved,uint32_t type,const void *data,uint32_t len) {
    struct packet q={.op=REG_SET,.a=(uintptr_t)h,.b=((uint64_t)type<<32)|len},r;
    if(reserved||len>128||!range(data,len)||!wide(q.data,name,128,1))return 87;
    memcpy(q.data+128,data,len);return registry_rpc(&q,&r);
}
static uint32_t __attribute__((ms_abi,noinline)) query_value(void *h,const uint16_t *name,void *reserved,uint32_t *type,void *data,uint32_t *size) {
    struct packet q={.op=REG_QUERY,.a=(uintptr_t)h},r;
    if(reserved||!aligned(size,4)||(type&&!aligned(type,4))||!wide(q.data,name,CAP,1))return 87;
    uint32_t cap=*size;
    if(data&&!range(data,cap))return 87;
    uint32_t status=registry_rpc(&q,&r);
    if(status)return status;
    uint32_t len=(uint32_t)r.b,kind=(uint32_t)(r.b>>32);
    if(len>CAP)return 31;
    *size=len;if(type)*type=kind;
    if(!data)return 0;
    if(cap<len)return 234;
    memcpy(data,r.data,len);return 0;
}
static uint32_t __attribute__((ms_abi,noinline)) delete_value(void *h,const uint16_t *name) {
    struct packet q={.op=REG_DELETE,.a=(uintptr_t)h},r;
    if(!wide(q.data,name,CAP,1))return 87;
    return registry_rpc(&q,&r);
}
static uint32_t __attribute__((ms_abi,noinline)) close_key(void *h) {
    struct packet q={.op=REG_CLOSE,.a=(uintptr_t)h},r;
    return registry_rpc(&q,&r);
}
