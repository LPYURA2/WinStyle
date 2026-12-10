"""Build-time validation of the fixed, owned dynamic DLL fixture only."""
from pathlib import Path
from pecheck import Image, require
from pemap import model
APIS=('GetCommandLineW','GetModuleHandleW','GetModuleFileNameW','GetLastError','SetLastError','GetCurrentProcessId','CreateEventW','SetEvent','ResetEvent','WaitForSingleObject','CloseHandle','VirtualAlloc','VirtualFree','VirtualProtect','LoadLibraryA','GetProcAddress','FreeLibrary')

from runtime.profile import inspect_fixture as inspect_profile

def inspect_fixture(raw):
    return inspect_profile(raw,APIS)

def dll_fixture(raw):
    from peexports import inspect_dll
    i=Image(raw,allow_dll=True)
    require(i.is_dll and i.entry==0 and not i.import_slots and not i.reloc_targets,'DLL profile')
    require(i.size<=65536 and i.size%4096==0,'DLL size')
    require(all(not z or n==0 for n,(_,z) in enumerate(i.dirs)),'DLL directories')
    code=[s for s in i.sections if s.flags&0x20000000]
    require(len(code)==1,'DLL code')
    s=code[0]
    require(s.rva%4096==0 and s.span<=4096 and s.flags&0xe0000000==0x60000000,'DLL page')
    exports=inspect_dll(raw)['exports']
    require(len(exports)==1,'DLL exports')
    e=exports[0]
    require(e['names']==['demo'] and e['ordinal']==1 and e['forwarder'] is None and
            s.rva<=e['rva']<s.rva+s.virtual_size,'DLL export')
    return model(raw,allow_dll=True).data,s.rva,e['rva']

def main():
    data,entry,code,span,slots=inspect_fixture(Path('build/ws05b/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,
            **{'IAT_'+name:offset for name,offset in slots.items()}}
    Path('build/ws05b/fixture.h').write_text(
        'static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'
        +'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
    dll,code,entry=dll_fixture(Path('build/dependency.dll').read_bytes())
    with Path('build/ws05b/fixture.h').open('a') as f:
        f.write('static const unsigned char dll_data[] = {'+','.join(map(str,dll))+'};\n'
                +f'enum {{ DLL_CODE={code}, DLL_EXPORT={entry} }};\n')

if __name__=='__main__':
    main()
