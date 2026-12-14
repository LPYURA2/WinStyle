"""Static loader orchestration tests using only repository-built PE fixtures."""
from dataclasses import FrozenInstanceError
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from pebind import ROOT
from pecheck import Image, Rejected, Unsupported
from runtime.load_plan import prepare_load_plan, ADDRESS_LIMIT

EXE = Path('build/import_reloc.exe').read_bytes()
DEPENDENCY = Path('build/dependency.dll').read_bytes()
BRIDGE = Path('build/bridge.dll').read_bytes()
GRAPH = Path('build/bridge_root.exe').read_bytes()
FIXED = Path('ws01/build/fixture.exe').read_bytes()
CATALOG = {'dependency.dll': DEPENDENCY, 'bridge.dll': BRIDGE}


class StaticLoadPlanTests(unittest.TestCase):
    def test_source_identity_and_imports(self):
        result = prepare_load_plan(GRAPH, CATALOG)
        self.assertEqual(tuple(module.name for module in result.modules),
                         (ROOT, 'bridge.dll', 'dependency.dll'))
        self.assertEqual(result.modules[0].source_sha256, sha256(GRAPH).hexdigest())
        self.assertEqual(result.modules[2].source_sha256, sha256(DEPENDENCY).hexdigest())
        layouts = dict(result.linked.images)
        for binding in result.linked.patches:
            self.assertEqual(struct.unpack_from('<Q', layouts[binding.owner].data, binding.slot_rva)[0],
                             layouts[binding.target].base + binding.target_rva)
        self.assertFalse(result.execution_allowed)
        self.assertFalse(result.linked.execution_allowed)

    def test_preferred_address_preserved(self):
        result = prepare_load_plan(EXE, CATALOG)
        for module in result.modules:
            self.assertEqual(module.preferred_base, module.planned_base)

    def test_relocatable_image_avoids_reserved_range(self):
        image = Image(EXE)
        self.assertGreater(image.reloc_count, 0)
        reserved = ((image.base, image.base + image.size),)
        result = prepare_load_plan(EXE, CATALOG, reserved=reserved)
        module = result.modules[0]
        self.assertNotEqual(module.planned_base, image.base)
        self.assertEqual(module.planned_base % 65536, 0)
        self.assertEqual(dict(result.linked.images)[ROOT].relocations, image.reloc_count)
        self.assertTrue(module.planned_base + module.image_size <= reserved[0][0]
                        or module.planned_base >= reserved[0][1])

    def test_fixed_image_collision(self):
        image = Image(FIXED)
        self.assertEqual(image.reloc_count, 0)
        with self.assertRaisesRegex(Unsupported, 'fixed image address collision'):
            prepare_load_plan(FIXED, {}, reserved=((image.base, image.base + image.size),))

    def test_invalid_reserved_ranges(self):
        for reserved in ([], ((0, 4096),), ((65536, 65537),),
                         ((65536, 73728), (69632, 77824)), ((65536, ADDRESS_LIMIT + 4096),)):
            with self.subTest(reserved=reserved), self.assertRaises(Rejected):
                prepare_load_plan(FIXED, {}, reserved=reserved)

    def test_missing_dependency(self):
        with self.assertRaisesRegex(Rejected, 'missing DLL'):
            prepare_load_plan(GRAPH, {'bridge.dll': BRIDGE})

    def test_immutable_result(self):
        result = prepare_load_plan(FIXED, {})
        with self.assertRaises(FrozenInstanceError):
            result.execution_allowed = True
        self.assertIsInstance(dict(result.linked.images)[ROOT].data, bytes)

    def test_directory_disclosure(self):
        result = prepare_load_plan(EXE, CATALOG)
        parsed = Image(EXE)
        self.assertEqual(result.modules[0].parser_unchecked_directories, tuple(parsed.unchecked))
        self.assertIn(12, result.modules[0].populated_directories)

    def test_repeatable(self):
        reversed_catalog = dict(reversed(list(CATALOG.items())))
        self.assertEqual(prepare_load_plan(GRAPH, CATALOG), prepare_load_plan(GRAPH, reversed_catalog))

    def test_malformed_and_mutable_inputs(self):
        for executable in (b'MZ', bytearray(EXE)):
            with self.assertRaises(Rejected):
                prepare_load_plan(executable, CATALOG)
