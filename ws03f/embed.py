"""Build-time validation of the fixed, owned event fixture only."""
from pathlib import Path
from pecheck import Image, require
from pemap import model
APIS=('CreateEventW','SetEvent','ResetEvent','WaitForSingleObject','CloseHandle')

def inspect_fixture(raw):
    require(type(raw) is bytes,'immutable fixture')
    i=Image(raw)
    require(i.size<=65536 and i.size%4096==0,'fixture size')
    require(not i.reloc_targets,'fixture relocations unsupported')
    require(len(i.import_slots)==len(APIS) and len(i.iat_terminators)==1,'import count')
    start,size=i.directory(12)
    slots={}
    for dll,symbol,slot,original in i.import_slots:
        require(dll.lower()=='kernel32.dll' and symbol in APIS and symbol not in slots,'unexpected API')
        require(i.u64(i.rva(slot,8))==original,'IAT differs from lookup')
        require(size and start<=slot and slot+8<=start+size,'IAT range')
        require(not i.section(slot,8).flags&0x20000000,'executable IAT')
        slots[symbol]=slot
    require(set(slots)==set(APIS),'API set')
    term=i.iat_terminators[0]
    require(sorted(slots.values())==list(range(start,start+8*len(APIS),8)) and
            term==start+8*len(APIS) and term+8<=start+size,'IAT layout')
    code=[s for s in i.sections if s.flags&0x20000000]
    require(len(code)==1 and code[0].name=='.text','one code section')
    s=code[0]
    require(s.rva%4096==0 and s.flags&0xe0000000==0x60000000,'code protection')
    span=((s.span+4095)//4096)*4096
    require(s.rva+span<=i.size,'code range')
    require(all(not sec.flags&0x80000000 for sec in i.sections),'writable section unsupported')
    require(all(not z or n in (1,3,12) for n,(_,z) in enumerate(i.dirs)),'unsupported fixture directory')
    require(s.rva<=i.entry<s.rva+s.virtual_size,'entry range')
    return model(raw).data,i.entry,s.rva,span,slots

def main():
    data,entry,code,span,slots=inspect_fixture(Path('build/ws03f/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,
            **{'IAT_'+name:offset for name,offset in slots.items()}}
    Path('build/ws03f/fixture.h').write_text(
        'static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'
        +'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':
    main()
