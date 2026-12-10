"""Shared, narrow build-time profile for owned PE fixtures; not a security approval."""
from pecheck import Image, require
from pemap import model

def inspect_fixture(raw,APIS,*,extra_dirs=(),library='kernel32.dll'):
    require(type(raw) is bytes,'immutable fixture')
    i=Image(raw)
    require(i.size<=65536 and i.size%4096==0,'fixture size')
    require(not i.reloc_targets,'fixture relocations unsupported')
    expected={library:set(APIS)} if type(library) is str else {k:set(v) for k,v in library.items()}
    require(set().union(*expected.values())==set(APIS) and sum(map(len,expected.values()))==len(APIS),'API profile')
    require(len(i.import_slots)==len(APIS) and len(i.iat_terminators)==len(expected),'import count')
    start,size=i.directory(12)
    slots={}
    groups={k:[] for k in expected}
    for dll,symbol,slot,original in i.import_slots:
        require(dll.lower() in expected and symbol in expected[dll.lower()] and symbol not in slots,'unexpected API')
        require(i.u64(i.rva(slot,8))==original,'IAT differs from lookup')
        require(size and start<=slot and slot+8<=start+size,'IAT range')
        require(not i.section(slot,8).flags&0x20000000,'executable IAT')
        slots[symbol]=slot
        groups[dll.lower()].append(slot)
    require(set(slots)==set(APIS),'API set')
    terms=set(i.iat_terminators)
    require(len(terms)==len(expected),'duplicate terminator')
    for group in groups.values():
        require(bool(group),'missing import library')
        g=sorted(group)
        require(g==list(range(g[0],g[0]+8*len(g),8)) and g[-1]+8 in terms,'IAT group')
        term=g[-1]+8
        require(start<=term and term+8<=start+size and i.u64(i.rva(term,8))==0,'IAT terminator')
        require(not i.section(term,8).flags&0x20000000,'executable terminator')
        terms.remove(term)
    require(not terms,'unexpected terminator')
    require(sorted(list(slots.values())+list(i.iat_terminators))==list(range(start,start+8*(len(APIS)+len(expected)),8)),'IAT layout')
    code=[s for s in i.sections if s.flags&0x20000000]
    require(len(code)==1 and code[0].name=='.text','one code section')
    s=code[0]
    require(s.rva%4096==0 and s.flags&0xe0000000==0x60000000,'code protection')
    span=((s.span+4095)//4096)*4096
    require(s.rva+span<=i.size,'code range')
    require(all(not sec.flags&0x80000000 for sec in i.sections),'writable section unsupported')
    require(all(not z or n in (1,3,12)+extra_dirs for n,(_,z) in enumerate(i.dirs)),'unsupported fixture directory')
    require(s.rva<=i.entry<s.rva+s.virtual_size,'entry range')
    return model(raw).data,i.entry,s.rva,span,slots

