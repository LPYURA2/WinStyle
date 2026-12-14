"""Static import coverage for the laboratory runtime, never launch approval."""
from dataclasses import dataclass, field

from pebind import ROOT
from pecheck import Image, require
from peresolve import Resolver, module_key, MAX_FORWARDERS
from ws09g.embed import LIBRARIES as FIXTURE_LIBRARIES

# Freeze a snapshot of the tested import contract. Names do not imply that
# arbitrary arguments or applications are supported by the fixture runtime.
PROFILE_NAME = 'WS-09G laboratory'
RUNTIME_EXPORTS = {
    library: frozenset(symbols) for library, symbols in FIXTURE_LIBRARIES.items()
}


@dataclass(frozen=True)
class ImportDiagnostic:
    owner: str
    library: str
    symbol: str | int
    status: str
    target_library: str
    target_symbol: str | int


@dataclass(frozen=True)
class ModuleDiagnostic:
    name: str
    unchecked_directories: tuple[int, ...]


@dataclass(frozen=True)
class CompatibilityReport:
    profile: str
    modules: tuple[ModuleDiagnostic, ...]
    imports: tuple[ImportDiagnostic, ...]
    execution_allowed: bool = field(default=False, init=False)

    @property
    def unresolved_imports(self):
        return tuple(item for item in self.imports
                     if item.status not in ('laboratory_api', 'catalog_export'))


def _inspect_target(resolver, library, symbol):
    """Follow a bounded chain through explicit catalog exports or known APIs."""
    visited = set()
    for _ in range(MAX_FORWARDERS + 1):
        resolver.tick()
        if library in RUNTIME_EXPORTS:
            status = ('laboratory_api' if symbol in RUNTIME_EXPORTS[library]
                      else 'unsupported_runtime_export')
            return status, library, symbol
        if library not in resolver.catalog:
            return 'missing_library', library, symbol

        _, names, ordinals = resolver.load(library)
        entry = (ordinals if type(symbol) is int else names).get(symbol)
        if entry is None:
            return 'missing_catalog_export', library, symbol
        identity = (library, entry['ordinal'])
        if identity in visited:
            return 'forwarder_cycle', library, symbol
        visited.add(identity)
        if entry['forwarder'] is None:
            return 'catalog_export', library, symbol

        module, _, symbol = entry['forwarder'].rpartition('.')
        library = module_key(module, forwarder=True)
        if symbol.startswith('#'):
            symbol = int(symbol[1:])
    return 'forwarder_depth_limit', library, symbol


def diagnose_imports(executable, catalog):
    """Inspect normal imports, including reachable DLLs, without executing code.

    Malformed inputs and exhausted parser budgets raise the existing typed
    exceptions. Unknown APIs and missing dependencies are report entries.
    Delay imports, dynamic calls and full ABI semantics are not assessed.
    """
    require(type(executable) is bytes, 'immutable executable required')
    root = Image(executable)
    resolver = Resolver(catalog)
    require(not set(resolver.catalog).intersection(RUNTIME_EXPORTS),
            'catalog cannot shadow laboratory runtime library')
    modules = []
    diagnostics = []
    inspected = set()

    def inspect_module(owner, image):
        modules.append(ModuleDiagnostic(owner, tuple(image.unchecked)))
        for library, symbols in image.import_refs:
            canonical_library = module_key(library)
            for symbol in symbols:
                resolver.tick()
                status, target_library, target_symbol = _inspect_target(
                    resolver, canonical_library, symbol)
                diagnostics.append(ImportDiagnostic(
                    owner, canonical_library, symbol, status, target_library, target_symbol))

    inspect_module(ROOT, root)
    while True:
        pending = [name for name in resolver.modules if name not in inspected]
        if not pending:
            break
        for name in pending:
            inspected.add(name)
            inspect_module(name, resolver.modules[name][0])
    return CompatibilityReport(PROFILE_NAME, tuple(modules), tuple(diagnostics))
