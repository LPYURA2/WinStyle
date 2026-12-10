from pathlib import Path
from runtime.profile import inspect_fixture
LIBRARIES={'user32.dll':('CreateWindowExW','ShowWindow','GetDC','ReleaseDC','PeekMessageW','DestroyWindow'),'gdi32.dll':('SetPixel','SetDIBitsToDevice')}
APIS=tuple(s for a in LIBRARIES.values() for s in a)
def prepare(raw):return inspect_fixture(raw,APIS,library=LIBRARIES)
def main():
    data,entry,code,span,slots=prepare(Path('build/ws07g/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,**{'IAT_'+n:o for n,o in slots.items()}}
    Path('build/ws07g/fixture.h').write_text('static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'+'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':main()
