"""Preparation report tests for owned binaries; no code execution."""
from dataclasses import FrozenInstanceError
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from pecheck import Rejected
from runtime.api_contract import RUNTIME_EXPORTS
from runtime.preparation import prepare_application
from ws09g.embed import LIBRARIES

PROFILE = Path('build/ws09g/fixture.exe').read_bytes()
EXE = Path('build/import_reloc.exe').read_bytes()
DEPENDENCY = Path('build/dependency.dll').read_bytes()
FIXED = Path('ws01/build/fixture.exe').read_bytes()


class PreparationTests(unittest.TestCase):
    def test_contract_matches_fixture(self):
        self.assertEqual(dict(RUNTIME_EXPORTS),
                         {name: frozenset(symbols) for name, symbols in LIBRARIES.items()})
        self.assertEqual(sum(map(len, RUNTIME_EXPORTS.values())), 56)
        with self.assertRaises(TypeError):
            RUNTIME_EXPORTS['other.dll'] = frozenset()

    def test_runtime_names_not_addresses(self):
        with patch('runtime.preparation.prepare_load_plan') as linker:
            report = prepare_application(PROFILE, {})
            linker.assert_not_called()
        self.assertEqual(report.status, 'runtime_binding_required')
        self.assertIsNone(report.static_plan)
        self.assertFalse(report.execution_allowed)
        self.assertEqual(len(report.compatibility.imports), 56)

    def test_missing_import_precedes_linking(self):
        with patch('runtime.preparation.prepare_load_plan') as linker:
            report = prepare_application(EXE, {})
            linker.assert_not_called()
        self.assertEqual(report.status, 'unresolved_imports')
        self.assertEqual(len(report.compatibility.unresolved_imports), 1)
        self.assertIsNone(report.static_plan)

    def test_catalog_only_model(self):
        result = prepare_application(EXE, {'dependency.dll': DEPENDENCY})
        self.assertEqual(result.status, 'static_model_ready')
        self.assertEqual(result.executable_sha256, sha256(EXE).hexdigest())
        self.assertIsNotNone(result.static_plan)
        self.assertFalse(result.static_plan.execution_allowed)
        self.assertFalse(result.execution_allowed)

    def test_no_import_model(self):
        result = prepare_application(FIXED, {})
        self.assertEqual(result.status, 'static_model_ready')
        self.assertEqual(result.static_plan.linked.patches, ())

    def test_static_rejection_visible(self):
        with patch('runtime.preparation.prepare_load_plan', side_effect=Rejected('model collision')):
            result = prepare_application(FIXED, {})
        self.assertEqual(result.status, 'static_plan_rejected')
        self.assertEqual(result.reason, 'model collision')
        self.assertIsNone(result.static_plan)
        self.assertFalse(result.execution_allowed)

    def test_immutable_report(self):
        result = prepare_application(FIXED, {})
        with self.assertRaises(FrozenInstanceError):
            result.execution_allowed = True
        self.assertEqual(result, prepare_application(FIXED, {}))

    def test_invalid_inputs(self):
        for raw, catalog in ((b'MZ', {}), (bytearray(EXE), {}), (EXE, [])):
            with self.subTest(raw_type=type(raw), catalog_type=type(catalog)):
                with self.assertRaises(Rejected):
                    prepare_application(raw, catalog)
