"""Shared C/Python API registry and fixture import consistency."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import unittest

from pecheck import Rejected
from runtime.api_binding import load_bindings, parse_bindings, describe_slots
from runtime.api_contract import RUNTIME_EXPORTS
from ws09g.embed import prepare

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / 'runtime/api_bindings.def').read_text(encoding='ascii')
FIXTURE = ROOT / 'build/ws09g/fixture.exe'


class ApiBindingTests(unittest.TestCase):
    def test_exact_contract(self):
        bindings = load_bindings()
        self.assertEqual(len(bindings), 56)
        self.assertEqual({(entry.library, entry.export) for entry in bindings},
                         {(library, name) for library, names in RUNTIME_EXPORTS.items() for name in names})
        self.assertEqual(len({entry.export for entry in bindings}), 56)

    def test_actual_fixture_slots(self):
        data, _, _, _, slots, _ = prepare(FIXTURE.read_bytes())
        described = describe_slots(load_bindings(), slots, len(data))
        self.assertEqual(len(described), 56)
        self.assertEqual({entry.slot_rva for entry in described}, set(slots.values()))

    def test_native_registry_used(self):
        child = (ROOT / 'ws09g/child.c').read_text()
        self.assertIn('#include "../runtime/api_bindings.def"', child)
        self.assertIn('PATCH(name, implementation)', child)
        self.assertNotIn('PATCH(CreateFileA,create_file);', child)

    def test_missing_and_duplicate_binding(self):
        line = next(line for line in SOURCE.splitlines() if line.startswith('WS_API'))
        for source in (SOURCE.replace(line, '', 1), SOURCE + line + '\n'):
            with self.assertRaises(Rejected):
                parse_bindings(source)

    def test_unknown_export_and_invalid_syntax(self):
        for source in (SOURCE.replace('CreateFileA', 'UnknownApi', 1),
                       SOURCE + 'arbitrary text\n', SOURCE.replace('kernel32,', 'other,', 1)):
            with self.assertRaises(Rejected):
                parse_bindings(source)

    def test_invalid_slot_metadata(self):
        data, _, _, _, slots, _ = prepare(FIXTURE.read_bytes())
        bindings = load_bindings()
        first, second = list(slots)[:2]
        for offset in (-8, len(data), slots[second], 1, True):
            changed = dict(slots)
            changed[first] = offset
            with self.assertRaises(Rejected):
                describe_slots(bindings, changed, len(data))
        changed = dict(slots)
        del changed[first]
        with self.assertRaises(Rejected):
            describe_slots(bindings, changed, len(data))

    def test_immutable_records(self):
        entry = load_bindings()[0]
        with self.assertRaises(FrozenInstanceError):
            entry.implementation = 'different'
