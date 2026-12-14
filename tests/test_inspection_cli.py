"""Static inspection CLI tests; subprocesses run Python, not guest PE."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pecheck import Rejected
from runtime.inspection_cli import read_catalog, read_image

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / 'build/import_reloc.exe'
DLL = ROOT / 'build/dependency.dll'
PROFILE = ROOT / 'build/ws09g/fixture.exe'
FIXED = ROOT / 'ws01/build/fixture.exe'


class InspectionCliTests(unittest.TestCase):
    def invoke(self, *args):
        process = subprocess.run(
            [sys.executable, '-m', 'runtime.inspection_cli', *map(str, args)],
            cwd=ROOT, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(process.stderr, '')
        report = json.loads(process.stdout)
        self.assertEqual(report['report_version'], 1)
        self.assertFalse(report['execution_allowed'])
        return process.returncode, report

    def test_static_model(self):
        code, result = self.invoke(EXE, '--dll', 'dependency.dll=' + str(DLL))
        self.assertEqual((code, result['status']), (0, 'static_model_ready'))
        self.assertEqual(result['static_model']['verification']['module_count'], 2)
        self.assertFalse(result['static_model']['verification']['execution_allowed'])
        self.assertNotIn('data', result['static_model']['modules'][0])

    def test_no_import(self):
        code, result = self.invoke(FIXED)
        self.assertEqual(code, 0)
        self.assertEqual(result['static_model']['verification']['import_count'], 0)

    def test_unresolved_dependency(self):
        code, result = self.invoke(EXE)
        self.assertEqual((code, result['status']), (3, 'unresolved_imports'))
        self.assertEqual(result['unresolved_import_count'], 1)
        self.assertIsNone(result['static_model'])

    def test_runtime_contract(self):
        code, result = self.invoke(PROFILE)
        self.assertEqual((code, result['status']), (3, 'runtime_binding_required'))
        self.assertEqual(len(result['imports']), 56)
        self.assertEqual(result['unresolved_import_count'], 0)

    def test_duplicate_dependency(self):
        code, result = self.invoke(EXE, '--dll', 'dependency.dll=' + str(DLL),
                                   '--dll', 'DEPENDENCY.DLL=' + str(DLL))
        self.assertEqual((code, result['status']), (1, 'rejected'))
        self.assertIn('duplicate', result['reason'])

    def test_bad_catalog_argument(self):
        code, result = self.invoke(EXE, '--dll', 'dependency.dll')
        self.assertEqual((code, result['status']), (1, 'rejected'))

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            code, result = self.invoke(Path(directory) / 'missing.exe')
        self.assertEqual((code, result['status']), (1, 'rejected'))

    def test_invalid_pe(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'broken.exe'
            path.write_bytes(b'bad')
            code, result = self.invoke(path)
        self.assertEqual((code, result['status']), (1, 'rejected'))

    def test_read_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'data'
            path.write_bytes(b'abcd')
            self.assertEqual(read_image(path, 4), b'abcd')
            with self.assertRaises(Rejected):
                read_image(path, 3)

    def test_catalog_budget(self):
        with self.assertRaisesRegex(Rejected, 'module limit'):
            read_catalog(['dependency.dll=x'] * 65)
