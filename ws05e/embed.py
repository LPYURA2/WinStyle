"""Build-time validation of own fixed thread fixture."""
from pathlib import Path
from pecheck import Image,require
from pemap import model
from runtime.profile import inspect_fixture
APIS=('CreateThread','WaitForSingleObject','GetExitCodeThread','CloseHandle','GetCurrentThreadId','GetLastError','SetLastError')

def prepare(raw):
    # The common profile excludes exports. This owned EXE has a single named
    # export to identify the sole allowed callback. Validate it separately.
    i=Image(raw)
    r,z=i.directory(0)
    require(z>=40,'callback export directory')
    _,_,_,_,_,base,nf,nn,eat,names,ords=i.unpack('<IIHHIIIIIII',i.rva(r,40))
    require(nf==nn==1 and base==1,'one callback export')
    require(i.u16(i.rva(ords,2))==0,'callback ordinal')
    require(i.string(i.u32(i.rva(names,4)))=='callback','callback name')
    callback=i.u32(i.rva(eat,4))
    sec=i.section(callback,1)
    require(sec.flags&0x20000000 and callback<sec.rva+sec.virtual_size,'callback code')
    data,entry,code,span,slots=inspect_fixture(raw,APIS,extra_dirs=(0,))
    require(code<=callback<code+span,'callback page')
    return data,entry,code,span,slots,callback

def main():
    data,entry,code,span,slots,callback=prepare(Path('build/ws05e/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,'FIX_CALLBACK':callback,
            **{'IAT_'+name:offset for name,offset in slots.items()}}
    Path('build/ws05e/fixture.h').write_text(
        'static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'
        +'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':main()
