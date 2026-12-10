"""Fixed own acyclic fixture graph, no arbitrary executable input."""
from pathlib import Path
from pecheck import Image,require
from pebind import link,ROOT
from ws04c.embed import round_page,MAX_FIXTURE,PAGE

def prepare(mode):
    require(mode in ('normal','fail'),'fixture mode')
    d=Path('build/ws05c')
    raw=(d/mode/'root.exe').read_bytes()
    cat={'top.dll':(d/mode/'top.dll').read_bytes(),'leaf.dll':(d/'leaf.dll').read_bytes()}
    meta={k:Image(v,allow_dll=k!=ROOT) for k,v in {ROOT:raw,**cat}.items()}
    result=link(raw,cat)
    order=[]
    active=set()
    def visit(k):
        require(k not in active,'init cycle unsupported')
        if k in order:return
        active.add(k)
        for name,_ in meta[k].import_refs:
            dep=name.lower()
            require(dep in cat,'dependency')
            visit(dep)
        active.remove(k)
        order.append(k)
    visit(ROOT)
    require(order==['leaf.dll','top.dll',ROOT],'fixture order')
    for k,i in meta.items():
        require(i.size<=MAX_FIXTURE and i.size%PAGE==0 and 0<i.headers<=PAGE,'image size')
        require(all(not z or n in (0,1,3,5,12) for n,(_,z) in enumerate(i.dirs)),'directory')
        ranges=[(0,PAGE)]
        for s in i.sections:
            span=round_page(s.span)
            require(s.rva%PAGE==0 and span>0 and s.rva+span<=i.size,'section bounds')
            require(not (s.flags&0x20000000 and s.flags&0x80000000),'W^X')
            ranges.append((s.rva,s.rva+span))
        Image.no_overlap(ranges,'page overlap')
        s=i.section(i.entry,1)
        require(s.flags&0x20000000 and i.entry<s.rva+s.virtual_size,'entry')
    for p in result.patches:
        s=meta[p.target].section(p.target_rva,1)
        require(s.flags&0x20000000 and p.target_rva<s.rva+s.virtual_size,'export')
    return result,meta,order

def generate():
    lines=[]
    for mode in ('normal','fail'):
        result,meta,order=prepare(mode)
        layouts=dict(result.images)
        refs=[];init=[]
        for j,k in enumerate(order):
            l=layouts[k];label=f'{mode}_{j}'
            lines.append(f'static const unsigned char {label}_data[] = '+'{'+','.join(map(str,l.data))+'};')
            perms=[]
            for s in meta[k].sections:
                perm=(1 if s.flags&0x40000000 else 0)|(2 if s.flags&0x80000000 else 0)|(4 if s.flags&0x20000000 else 0)
                perms.append('{'+f'{s.rva},{round_page(s.span)},{perm}'+'}')
            lines.append(f'static const struct section {label}_sections[] = '+'{'+','.join(perms)+'};')
            refs.append('{'+f'UINT64_C({l.base}),sizeof {label}_data,{label}_data,{label}_sections,sizeof {label}_sections/sizeof {label}_sections[0]'+'}')
            init.append(f'UINT64_C({l.base+l.entry_rva})')
        lines.append(f'static const struct image {mode}_images[] = '+'{'+','.join(refs)+'};')
        lines.append(f'static const uintptr_t {mode}_entries[] = '+'{'+','.join(init)+'};')
    Path('build/ws05c/linked.h').write_text('\n'.join(lines)+'\n')
if __name__=='__main__':generate()
