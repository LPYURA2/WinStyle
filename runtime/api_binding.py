"""Build-time binding registry for the existing fixed laboratory profile.

Entries identify native implementation symbols, not callable addresses.
Only the repository-built C fixture uses these names to bind imports.
"""
from dataclasses import dataclass
from pathlib import Path
import re

from pecheck import require
from runtime.api_contract import RUNTIME_EXPORTS

_RECORD = re.compile(r'WS_API\(([a-z][a-z0-9]*), ([A-Za-z_][A-Za-z_0-9]*), ([A-Za-z_][A-Za-z_0-9]*)\)')
_SOURCE = Path(__file__).with_name('api_bindings.def')


@dataclass(frozen=True)
class ApiBinding:
    library: str
    export: str
    implementation: str


@dataclass(frozen=True)
class BindingSlot:
    binding: ApiBinding
    slot_rva: int


def parse_bindings(source):
    """Parse the shared C registry and require exact laboratory API coverage."""
    require(type(source) is str and len(source) <= 16384, 'binding registry size')
    entries = []
    exports = set()
    for line in source.splitlines():
        line = line.strip()
        if not line or (line.startswith('/*') and line.endswith('*/')):
            continue
        match = _RECORD.fullmatch(line)
        require(match is not None, 'binding registry syntax')
        library, export, implementation = match.groups()
        library += '.dll'
        require(export in RUNTIME_EXPORTS.get(library, ()), 'unknown API binding')
        require(export not in exports, 'duplicate API binding')
        exports.add(export)
        entries.append(ApiBinding(library, export, implementation))
    expected = {(library, export) for library, names in RUNTIME_EXPORTS.items() for export in names}
    require({(entry.library, entry.export) for entry in entries} == expected,
            'incomplete API binding registry')
    return tuple(entries)


def load_bindings():
    return parse_bindings(_SOURCE.read_text(encoding='ascii'))


def describe_slots(bindings, slots, image_size):
    """Associate validated fixture IAT RVAs with registry entries.

    The caller must first use inspect_fixture; this is a consistency check,
    not a replacement for PE validation and not permission to execute.
    """
    require(type(bindings) is tuple and all(type(entry) is ApiBinding for entry in bindings),
            'binding records required')
    require(type(slots) is dict and type(image_size) is int and image_size > 0,
            'fixture slot metadata')
    require(len(bindings) == len(slots) and {entry.export for entry in bindings} == set(slots),
            'binding slot set')
    seen = set()
    result = []
    for entry in bindings:
        offset = slots[entry.export]
        require(type(offset) is int and 0 <= offset <= image_size - 8
                and offset % 8 == 0 and offset not in seen, 'invalid binding slot')
        seen.add(offset)
        result.append(BindingSlot(entry, offset))
    return tuple(result)
