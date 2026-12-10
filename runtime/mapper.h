#ifndef WS_RUNTIME_MAPPER_H
#define WS_RUNTIME_MAPPER_H
struct section { size_t offset,length; int protection; };
struct image {
    uintptr_t base;
    size_t size;
    const unsigned char *data;
    const struct section *sections;
    size_t nsections;
};
static void *reserve_exact(uintptr_t base,size_t size) {
    void *p=mmap((void *)base,size,PROT_READ|PROT_WRITE,
                 MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
    if(p==MAP_FAILED) return NULL;
    if((uintptr_t)p!=base) {munmap(p,size);return NULL;}
    return p;
}
static int map_image(const struct image *i) {
    unsigned char *p=reserve_exact(i->base,i->size);
    if(!p) return -1;
    memcpy(p,i->data,i->size);
    if(mprotect(p,i->size,PROT_NONE)||mprotect(p,4096,PROT_READ)) return -1;
    for(size_t j=0;j<i->nsections;j++) {
        const struct section *s=i->sections+j;
        if(!s->length||s->offset%4096||s->length%4096||s->offset>i->size||
           s->length>i->size-s->offset||(s->protection&~7)||
           (s->protection&6)==6) return -1;
        if(mprotect(p+s->offset,s->length,s->protection)) return -1;
    }
    return 0;
}
#endif
