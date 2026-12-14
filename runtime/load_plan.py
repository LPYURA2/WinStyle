"""Static preparation of PE images; no mapping into a process or code execution."""
from dataclasses import dataclass, field
from hashlib import sha256

from pebind import ROOT, Linked, link
from pecheck import Image, require, support
from pemap import MAX_MODEL
from peresolve import module_key, plan

ALLOCATION_ALIGNMENT = 65536
PAGE_SIZE = 4096
ADDRESS_LIMIT = 1 << 47
MAX_RESERVED_RANGES = 256


@dataclass(frozen=True)
class ModuleDescription:
    name: str
    source_sha256: str
    preferred_base: int
    planned_base: int
    image_size: int
    entry_rva: int
    populated_directories: tuple[int, ...]
    parser_unchecked_directories: tuple[int, ...]


@dataclass(frozen=True)
class LoadPlan:
    modules: tuple[ModuleDescription, ...]
    linked: Linked
    execution_allowed: bool = field(default=False, init=False)


def _align_address(value):
    return (value + ALLOCATION_ALIGNMENT - 1) & ~(ALLOCATION_ALIGNMENT - 1)


def _validate_reserved_ranges(reserved):
    require(type(reserved) is tuple and len(reserved) <= MAX_RESERVED_RANGES,
            'reserved address range count')
    for interval in reserved:
        require(type(interval) is tuple and len(interval) == 2, 'reserved address interval')
        start, end = interval
        require(type(start) is int and type(end) is int
                and ALLOCATION_ALIGNMENT <= start < end <= ADDRESS_LIMIT
                and start % PAGE_SIZE == end % PAGE_SIZE == 0,
                'reserved address bounds')
    Image.no_overlap(list(reserved), 'reserved address overlap')
    return list(reserved)


def _available(start, size, occupied):
    return start + size <= ADDRESS_LIMIT and all(
        start + size <= lower or start >= upper for lower, upper in occupied
    )


def _first_available(size, occupied):
    candidate = ALLOCATION_ALIGNMENT
    for lower, upper in sorted(occupied):
        if candidate + size <= lower:
            return candidate
        if candidate < upper:
            candidate = _align_address(upper)
    support(candidate + size <= ADDRESS_LIMIT, 'model address space exhausted')
    return candidate


def _assign_bases(images, reserved):
    occupied = _validate_reserved_ranges(reserved)
    selected = {}
    # Fixed images must retain their preferred address. Reserve them first so
    # a movable image cannot unnecessarily prevent a fixed DLL from loading.
    fixed = [name for name, image in images.items() if not image.reloc_count]
    movable = [name for name, image in images.items() if image.reloc_count]
    for name in fixed + movable:
        image = images[name]
        preferred = image.base
        if _available(preferred, image.size, occupied):
            base = preferred
        else:
            support(bool(image.reloc_count), 'fixed image address collision: ' + name)
            base = _first_available(image.size, occupied)
        occupied.append((base, base + image.size))
        selected[name] = base
    return selected


def prepare_load_plan(executable, catalog, *, reserved=()):
    """Return immutable, non-executable model bytes and source identity.

    reserved contains hypothetical occupied address intervals, never actual
    host mappings. A successful result is not approval to execute an image.
    """
    require(type(executable) is bytes and type(catalog) is dict, 'immutable input and explicit catalog')
    snapshot = dict(catalog)
    dependencies = plan(executable, snapshot)
    canonical = {module_key(name): raw for name, raw in snapshot.items()}
    sources = {ROOT: executable, **{name: canonical[name] for name in dependencies.modules}}
    images = {
        name: Image(raw, allow_dll=name != ROOT) for name, raw in sources.items()
    }
    require(all(image.size <= MAX_MODEL for image in images.values()), 'model image size limit')
    selected = _assign_bases(images, reserved)
    linked = link(executable, snapshot, bases=selected)
    descriptions = tuple(
        ModuleDescription(
            name=name,
            source_sha256=sha256(sources[name]).hexdigest(),
            preferred_base=image.base,
            planned_base=selected[name],
            image_size=image.size,
            entry_rva=image.entry,
            populated_directories=tuple(index for index, (_, size) in enumerate(image.dirs) if size),
            parser_unchecked_directories=tuple(image.unchecked),
        )
        for name, image in images.items()
    )
    return LoadPlan(descriptions, linked)
