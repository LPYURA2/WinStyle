"""Build-time only: reuse the narrow WS-03B fixture profile."""
from pathlib import Path
from ws03b.embed import inspect_fixture

image, entry, slot, code, span = inspect_fixture(Path('build/ws03c/fixture.exe').read_bytes())
Path('build/ws03c/fixture.h').write_text(
    'static const unsigned char fixture[] = {'+','.join(map(str,image))+'};\n'
    +f'enum {{ FIX_ENTRY={entry}, FIX_IAT={slot}, FIX_CODE={code}, FIX_CODE_SIZE={span} }};\n')
