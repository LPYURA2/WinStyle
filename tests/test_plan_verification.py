"""Consistency regression tests using the repository-built PE fixtures."""
from dataclasses import replace
from pathlib import Path
import unittest

from pecheck import Image, Rejected
from runtime.load_plan import prepare_load_plan
from runtime.plan_verification import verify_load_plan

EXE = Path('build/import_reloc.exe').read_bytes()
DEPENDENCY = Path('build/dependency.dll').read_bytes()
BRIDGE = Path('build/bridge.dll').read_bytes()
GRAPH = Path('build/bridge_root.exe').read_bytes()
CATALOG = {'dependency.dll': DEPENDENCY, 'bridge.dll': BRIDGE}


class PlanVerificationTests(unittest.TestCase):
    def setUp(self):
        self.plan = prepare_load_plan(GRAPH, CATALOG)

    def test_valid_plan(self):
        result = verify_load_plan(self.plan, GRAPH, CATALOG)
        self.assertEqual(result.module_count, 3)
        self.assertEqual(result.import_count, 2)
        self.assertEqual(result.image_bytes, sum(item.image_size for item in self.plan.modules))
        self.assertFalse(result.execution_allowed)

    def test_changed_executable(self):
        with self.assertRaisesRegex(Rejected, 'identity mismatch'):
            verify_load_plan(self.plan, GRAPH + b'x', CATALOG)

    def test_changed_dependency(self):
        changed = dict(CATALOG, **{'dependency.dll': DEPENDENCY + b'x'})
        with self.assertRaisesRegex(Rejected, 'module descriptions differ'):
            verify_load_plan(self.plan, GRAPH, changed)

    def test_changed_address(self):
        modules = (replace(self.plan.modules[0], planned_base=65536),) + self.plan.modules[1:]
        with self.assertRaisesRegex(Rejected, 'module descriptions differ'):
            verify_load_plan(replace(self.plan, modules=modules), GRAPH, CATALOG)

    def test_changed_import_patch(self):
        patches = self.plan.linked.patches
        changed = (replace(patches[0], model_address=1),) + patches[1:]
        candidate = replace(self.plan, linked=replace(self.plan.linked, patches=changed))
        with self.assertRaisesRegex(Rejected, 'import patches differ'):
            verify_load_plan(candidate, GRAPH, CATALOG)

    def test_changed_model_bytes(self):
        images = self.plan.linked.images
        name, layout = images[0]
        changed = bytes((layout.data[0] ^ 1,)) + layout.data[1:]
        candidate = replace(self.plan, linked=replace(
            self.plan.linked, images=((name, replace(layout, data=changed)),) + images[1:]))
        with self.assertRaisesRegex(Rejected, 'image layouts differ'):
            verify_load_plan(candidate, GRAPH, CATALOG)

    def test_mutable_model_rejected(self):
        images = self.plan.linked.images
        name, layout = images[0]
        candidate = replace(self.plan, linked=replace(
            self.plan.linked, images=((name, replace(layout, data=bytearray(layout.data))),) + images[1:]))
        with self.assertRaisesRegex(Rejected, 'immutable image'):
            verify_load_plan(candidate, GRAPH, CATALOG)

    def test_execution_flag_rejected(self):
        candidate = replace(self.plan, linked=replace(self.plan.linked, execution_allowed=True))
        with self.assertRaisesRegex(Rejected, 'non-executable linked model'):
            verify_load_plan(candidate, GRAPH, CATALOG)

    def test_reserved_ranges_must_match(self):
        image = Image(EXE)
        reserved = ((image.base, image.base + image.size),)
        candidate = prepare_load_plan(EXE, CATALOG, reserved=reserved)
        self.assertEqual(verify_load_plan(candidate, EXE, CATALOG, reserved=reserved).module_count, 2)
        with self.assertRaisesRegex(Rejected, 'module descriptions differ'):
            verify_load_plan(candidate, EXE, CATALOG)

    def test_missing_dependency_rejected(self):
        with self.assertRaisesRegex(Rejected, 'missing DLL'):
            verify_load_plan(self.plan, GRAPH, {'bridge.dll': BRIDGE})

    def test_wrong_image_count(self):
        candidate = replace(self.plan, linked=replace(self.plan.linked, images=()))
        with self.assertRaisesRegex(Rejected, 'image count'):
            verify_load_plan(candidate, GRAPH, CATALOG)
