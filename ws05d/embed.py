"""Fixed own fixture, shared narrow profile."""
from pathlib import Path
from runtime.profile import inspect_fixture
APIS=('GetCurrentThreadId','GetLastError','SetLastError','TlsAlloc','TlsFree','TlsGetValue','TlsSetValue')
def prepare(raw):return inspect_fixture(raw,APIS)
def main():
    data,entry,code,span,slots=prepare(Path('build/ws05d/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,
            **{'IAT_'+name:offset for name,offset in slots.items()}}
    Path('build/ws05d/fixture.h').write_text(
        'static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'
        +'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':main()
