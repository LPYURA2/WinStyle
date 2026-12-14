"""Build-time validation of the four owned callback exports and API contract."""
from pathlib import Path

from pecheck import Image, require
from runtime.profile import inspect_fixture
from runtime.api_binding import load_bindings, describe_slots
from ws05a.embed import dll_fixture
from ws09f.embed import LIBRARIES as PREVIOUS_LIBRARIES

LIBRARIES = dict(PREVIOUS_LIBRARIES)
LIBRARIES['kernel32.dll'] += (
    'CreateThread', 'GetExitCodeThread',
)
APIS = tuple(symbol for symbols in LIBRARIES.values() for symbol in symbols)
EXPORT_NAMES = {'callback', 'thread_context_entry', 'worker_callback', 'lifecycle_entry'}


def inspect_callback_exports(image):
    directory_rva, directory_size = image.directory(0)
    require(directory_size >= 40, 'callback export directory')
    _, _, _, _, _, ordinal_base, functions, names, address_table, name_table, ordinal_table = (
        image.unpack('<IIHHIIIIIII', image.rva(directory_rva, 40))
    )
    require(functions == names == len(EXPORT_NAMES) and ordinal_base == 1, 'four callback exports')
    exports = {}
    seen_ordinals = set()
    for index in range(names):
        name_rva = image.u32(image.rva(name_table + 4 * index, 4))
        name = image.string(name_rva)
        ordinal = image.u16(image.rva(ordinal_table + 2 * index, 2))
        require(name in EXPORT_NAMES and name not in exports, 'callback name')
        require(ordinal < functions and ordinal not in seen_ordinals, 'callback ordinal')
        seen_ordinals.add(ordinal)
        target = image.u32(image.rva(address_table + 4 * ordinal, 4))
        section = image.section(target, 1)
        require(
            section.flags & 0x20000000 and target < section.rva + section.virtual_size,
            'callback code',
        )
        exports[name] = target
    require(set(exports) == EXPORT_NAMES and len(set(exports.values())) == len(EXPORT_NAMES), 'callback set')
    return exports


def prepare(raw):
    callbacks = inspect_callback_exports(Image(raw))
    data, entry, code, span, slots = inspect_fixture(
        raw, APIS, extra_dirs=(0,), library=LIBRARIES,
    )
    require(all(code <= target < code + span for target in callbacks.values()), 'callback range')
    describe_slots(load_bindings(), slots, len(data))
    return data, entry, code, span, slots, callbacks


def main():
    directory = Path('build/ws09g')
    data, entry, code, span, slots, callbacks = prepare((directory / 'fixture.exe').read_bytes())
    fields = {
        'FIX_ENTRY': entry, 'FIX_CODE': code, 'FIX_CODE_SIZE': span,
        'FIX_CALLBACK': callbacks['callback'],
        'FIX_THREAD_ENTRY': callbacks['thread_context_entry'],
        'FIX_WORKER_CALLBACK': callbacks['worker_callback'],
        'FIX_LIFECYCLE_ENTRY': callbacks['lifecycle_entry'],
        **{'IAT_' + name: offset for name, offset in slots.items()},
    }
    library, library_code, library_export = dll_fixture(Path('build/dependency.dll').read_bytes())
    with (directory / 'fixture.h').open('w') as header:
        header.write('static const unsigned char fixture[] = {' + ','.join(map(str, data)) + '};\n')
        header.write('enum { ' + ', '.join(f'{name}={value}' for name, value in fields.items()) + ' };\n')
        header.write('static const unsigned char dll_data[] = {' + ','.join(map(str, library)) + '};\n')
        header.write(f'enum {{ DLL_CODE={library_code}, DLL_EXPORT={library_export} }};\n')


if __name__ == '__main__':
    main()
