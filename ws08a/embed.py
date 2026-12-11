from pathlib import Path
from runtime.profile import inspect_fixture
APIS=('waveOutOpen','waveOutPrepareHeader','waveOutWrite','waveOutUnprepareHeader','waveOutReset','waveOutClose')
def prepare(raw):return inspect_fixture(raw,APIS,library='winmm.dll')
def main():
    data,entry,code,span,slots=prepare(Path('build/ws08a/fixture.exe').read_bytes())
    fields={'FIX_ENTRY':entry,'FIX_CODE':code,'FIX_CODE_SIZE':span,**{'IAT_'+n:v for n,v in slots.items()}}
    Path('build/ws08a/fixture.h').write_text('static const unsigned char fixture[] = {'+','.join(map(str,data))+'};\n'+'enum { '+', '.join(f'{k}={v}' for k,v in fields.items())+' };\n')
if __name__=='__main__':main()
