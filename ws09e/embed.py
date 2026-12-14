from pathlib import Path
from pecheck import Image,require
from runtime.profile import inspect_fixture
from ws07c.embed import LIBRARIES as BASE
from ws09a.embed import LIBRARIES as SERVICES
LIBRARIES={**SERVICES,**BASE,'user32.dll':BASE['user32.dll']+('RegisterClassW','UnregisterClassW','DispatchMessageW','DefWindowProcW','PostQuitMessage','SetTimer','KillTimer')}
LIBRARIES['kernel32.dll']+=('VirtualAlloc','VirtualProtect','VirtualFree','GetCurrentProcessId','GetCommandLineW','GetModuleHandleW','GetModuleFileNameW','SetLastError')
LIBRARIES['kernel32.dll']+=('CreateEventW','SetEvent','ResetEvent','WaitForSingleObject')
LIBRARIES['kernel32.dll']+=('LoadLibraryA','GetProcAddress','FreeLibrary')
APIS=tuple(s for a in LIBRARIES.values() for s in a)
def prepare(raw):
    i=Image(raw);r,z=i.directory(0)
    require(z>=40,'callback export directory')
    _,_,_,_,_,base,nf,nn,eat,names,ords=i.unpack('<IIHHIIIIIII',i.rva(r,40))
    require(nf==nn==1 and base==1,'one callback export')
    require(i.u16(i.rva(ords,2))==0,'callback ordinal')
    require(i.string(i.u32(i.rva(names,4)))=='callback','callback name')
    callback=i.u32(i.rva(eat,4));sec=i.section(callback,1)
    require(sec.flags&0x20000000 and callback<sec.rva+sec.virtual_size,'callback code')
    data,entry,code,span,slots=inspect_fixture(raw,APIS,extra_dirs=(0,),library=LIBRARIES)
    require(code<=callback<code+span,'callback page')
    return data,entry,code,span,slots,callback
def main():
    data,entry,code,span,slots,callback=prepare(Path('build/ws09e/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,'FIX_CALLBACK':callback,**{'IAT_'+n:o for n,o in slots.items()}}
    Path('build/ws09e/fixture.h').write_text('static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'+'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
    from ws05a.embed import dll_fixture
    image, code_rva, export_rva = dll_fixture(Path('build/dependency.dll').read_bytes())
    with Path('build/ws09e/fixture.h').open('a') as header:
        header.write('static const unsigned char dll_data[] = {'+','.join(map(str,image))+'};\n')
        header.write(f'enum {{ DLL_CODE={code_rva}, DLL_EXPORT={export_rva} }};\n')
if __name__=='__main__':main()
