from pathlib import Path
from runtime.profile import inspect_fixture
from ws06b.embed import APIS as FILE
from ws06d.embed import APIS as REG
from ws08a.embed import APIS as AUDIO
APIS=FILE+REG+AUDIO
LIBRARIES={'kernel32.dll':FILE,'advapi32.dll':REG,'winmm.dll':AUDIO}
def prepare(raw):return inspect_fixture(raw,APIS,library=LIBRARIES)
def main():
    data,entry,code,span,slots=prepare(Path('build/ws09a/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,**{'IAT_'+n:v for n,v in slots.items()}}
    Path('build/ws09a/fixture.h').write_text('static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'+'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':main()
