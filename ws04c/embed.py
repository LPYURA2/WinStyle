"""Build-time linker for fixed, owned PE fixtures. Never accepts arbitrary files."""
from pathlib import Path
from pecheck import Image, require
from pebind import link, ROOT

PAGE=4096
MAX_FIXTURE=256*1024
SCENARIOS={
    'direct':('import_reloc.exe',('dependency.dll',),8,True),
    'graph':('bridge_root.exe',('bridge.dll','dependency.dll'),10,False),
    'ring':('ring_root.exe',('ring_a.dll','ring_b.dll'),2,False),
}

def round_page(n):
    return (n+PAGE-1)//PAGE*PAGE

def prepare(name):
    exe,dlls,expected,rebase=SCENARIOS[name]
    raw=Path('build',exe).read_bytes()
    cat={n:Path('build',n).read_bytes() for n in dlls}
    meta={k:Image(v,allow_dll=k!=ROOT) for k,v in {ROOT:raw,**cat}.items()}
    bases={ROOT:meta[ROOT].base+65536} if rebase else {}
    result=link(raw,cat,bases=bases)
    require(set(dict(result.images))==set(meta),'fixture graph')
    for key,layout in result.images:
        i=meta[key]
        require(i.size<=MAX_FIXTURE and i.size%PAGE==0,'fixture size')
        require(0<i.headers<=PAGE,'fixture headers')
        require(key==ROOT or i.entry==0,'DLL initialization unsupported')
        require(all(not z or n in (0,1,3,5,12) for n,(_,z) in enumerate(i.dirs)),
                'unsupported fixture directory')
        ranges=[(0,PAGE)]
        for s in i.sections:
            span=round_page(s.span)
            require(s.rva%PAGE==0 and span>0 and s.rva+span<=i.size,'section bounds')
            require(not (s.flags&0x20000000 and s.flags&0x80000000),'W^X')
            require(not (s.flags&0x80000000 and not s.flags&0x40000000),'write-only section')
            ranges.append((s.rva,s.rva+span))
        Image.no_overlap(ranges,'page overlap')
    for p in result.patches:
        s=meta[p.target].section(p.target_rva,1)
        require(s.flags&0x20000000 and p.target_rva<s.rva+s.virtual_size,'non-code export')
    return result,meta,expected

def generate():
    lines=[]
    for name in SCENARIOS:
        result,meta,expected=prepare(name)
        refs=[]
        for j,(key,layout) in enumerate(result.images):
            label=f'{name}_{j}'
            lines.append(f'static const unsigned char {label}_data[] = '+'{'+','.join(map(str,layout.data))+'};')
            perms=[]
            for s in meta[key].sections:
                perm=(1 if s.flags&0x40000000 else 0)|(2 if s.flags&0x80000000 else 0)|(4 if s.flags&0x20000000 else 0)
                perms.append('{'+f'{s.rva},{round_page(s.span)},{perm}'+'}')
            lines.append(f'static const struct section {label}_sections[] = '+'{'+','.join(perms)+'};')
            refs.append('{'+f'UINT64_C({layout.base}),sizeof {label}_data,{label}_data,{label}_sections,sizeof {label}_sections/sizeof {label}_sections[0]'+'}')
        root=dict(result.images)[ROOT]
        lines.append(f'static const struct image {name}_images[] = '+'{'+','.join(refs)+'};')
        lines.append(f'static const struct scenario {name}_case = '+'{'+f'{name}_images,sizeof {name}_images/sizeof {name}_images[0],UINT64_C({root.base+root.entry_rva}),{expected}'+'};')
    Path('build/ws04c/linked.h').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    generate()
