from pathlib import Path
from runtime.profile import inspect_fixture
from ws06b.embed import APIS as FILE
from ws06d.embed import APIS as REG
APIS=FILE+REG
LIBRARIES={'kernel32.dll':FILE,'advapi32.dll':REG}
def prepare(raw):return inspect_fixture(raw,APIS,library=LIBRARIES)
def main():
    data,entry,code,span,slots=prepare(Path('build/ws07a/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,
            **{'IAT_'+name:offset for name,offset in slots.items()}}
    Path('build/ws07a/fixture.h').write_text(
        'static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'
        +'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':main()
