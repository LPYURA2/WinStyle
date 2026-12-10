from pathlib import Path
from runtime.profile import inspect_fixture
APIS=('RegCreateKeyExW','RegOpenKeyExW','RegSetValueExW','RegQueryValueExW','RegDeleteValueW','RegCloseKey')
def prepare(raw):return inspect_fixture(raw,APIS,library='advapi32.dll')
def main():
    data,entry,code,span,slots=prepare(Path('build/ws06d/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,
            **{'IAT_'+name:offset for name,offset in slots.items()}}
    Path('build/ws06d/fixture.h').write_text(
        'static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'
        +'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':main()
