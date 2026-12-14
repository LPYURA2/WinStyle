"""Import diagnostics against owned PE fixtures; no execution."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import unittest

from pebind import ROOT
from pecheck import Image, Rejected
from runtime.api_diagnostics import diagnose_imports, RUNTIME_EXPORTS
from ws09g.embed import APIS

PROFILE = Path('build/ws09g/fixture.exe').read_bytes()
EXE = Path('build/import_reloc.exe').read_bytes()
DEPENDENCY = Path('build/dependency.dll').read_bytes()
BRIDGE = Path('build/bridge.dll').read_bytes()
GRAPH = Path('build/bridge_root.exe').read_bytes()
RING = Path('build/ring_root.exe').read_bytes()
CATALOG = {'dependency.dll': DEPENDENCY, 'bridge.dll': BRIDGE}


class ApiDiagnosticsTests(unittest.TestCase):
    def test_known_profile(self):
        report = diagnose_imports(PROFILE, {})
        self.assertEqual(len(report.imports), 56)
        self.assertEqual({item.symbol for item in report.imports}, set(APIS))
        self.assertEqual({item.status for item in report.imports}, {'laboratory_api'})
        self.assertEqual(report.unresolved_imports, ())
        self.assertFalse(report.execution_allowed)

    def test_unknown_runtime_export(self):
        self.assertIn(b'TlsAlloc\0', PROFILE)
        changed = PROFILE.replace(b'TlsAlloc\0', b'XlsAlloc\0')
        report = diagnose_imports(changed, {})
        self.assertEqual(len(report.unresolved_imports), 1)
        item = report.unresolved_imports[0]
        self.assertEqual((item.symbol, item.status), ('XlsAlloc', 'unsupported_runtime_export'))

    def test_missing_library(self):
        report = diagnose_imports(EXE, {})
        self.assertEqual(len(report.unresolved_imports), 1)
        self.assertEqual(report.unresolved_imports[0].status, 'missing_library')
        self.assertEqual(report.unresolved_imports[0].library, 'dependency.dll')

    def test_transitive_library(self):
        report = diagnose_imports(GRAPH, CATALOG)
        self.assertEqual(tuple(module.name for module in report.modules),
                         (ROOT, 'bridge.dll', 'dependency.dll'))
        self.assertEqual({item.status for item in report.imports}, {'catalog_export'})
        self.assertEqual(report.unresolved_imports, ())

    def test_transitive_missing_library(self):
        report = diagnose_imports(GRAPH, {'bridge.dll': BRIDGE})
        self.assertEqual(len(report.unresolved_imports), 1)
        item = report.unresolved_imports[0]
        self.assertEqual((item.owner, item.target_library, item.status),
                         ('bridge.dll', 'dependency.dll', 'missing_library'))

    def test_missing_export(self):
        self.assertIn(b'demo\0', EXE)
        changed = EXE.replace(b'demo\0', b'demX\0')
        report = diagnose_imports(changed, CATALOG)
        self.assertEqual(report.unresolved_imports[0].status, 'missing_catalog_export')

    def test_ordinary_dependency_cycle(self):
        catalog = {name: Path('build', name).read_bytes() for name in ('ring_a.dll', 'ring_b.dll')}
        report = diagnose_imports(RING, catalog)
        self.assertEqual(len(report.modules), 3)
        self.assertFalse(report.unresolved_imports)

    def test_catalog_cannot_shadow_runtime(self):
        with self.assertRaisesRegex(Rejected, 'shadow'):
            diagnose_imports(PROFILE, {'KERNEL32.DLL': DEPENDENCY})

    def test_reproducibility_and_immutability(self):
        first = diagnose_imports(GRAPH, CATALOG)
        self.assertEqual(first, diagnose_imports(GRAPH, dict(reversed(list(CATALOG.items())))))
        with self.assertRaises(FrozenInstanceError):
            first.execution_allowed = True

    def test_directory_disclosure(self):
        report = diagnose_imports(PROFILE, {})
        self.assertEqual(report.modules[0].unchecked_directories, tuple(Image(PROFILE).unchecked))

    def test_bad_inputs(self):
        for raw in (b'MZ', bytearray(EXE)):
            with self.assertRaises(Rejected):
                diagnose_imports(raw, {})
        with self.assertRaises(Rejected):
            diagnose_imports(EXE, {'dependency.dll': b'MZ'})

    def test_provider_contract(self):
        self.assertEqual(sum(map(len, RUNTIME_EXPORTS.values())), 56)
        self.assertEqual(set(RUNTIME_EXPORTS), {'kernel32.dll', 'advapi32.dll', 'winmm.dll',
                                                'user32.dll', 'gdi32.dll'})
