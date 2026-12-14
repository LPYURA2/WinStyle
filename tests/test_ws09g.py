"""Regression tests for the unified thread context profile."""
import io
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

from pecheck import Image
from wsbroker import ProtocolError
from wsfiles import FileBroker, Grant
from wsregistry import Registry
from wsaudio import AudioService
from wswindows import WindowService
from ws09g.broker import CHILD, run
from ws09g.embed import APIS, LIBRARIES, prepare


class FixtureClock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        self.now += 20_000_000
        return self.now


class UnifiedThreadLifecycle(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.documents = root / 'Documents'
        projects = root / 'Projects'
        runtime = root / 'Runtime'
        for directory in (self.documents, projects, runtime):
            directory.mkdir()
        (projects / 'native.txt').write_bytes(b'native file')
        (runtime / 'engine.dll').write_bytes(b'engine')
        self.grants = [
            Grant('C', ('Documents',), str(self.documents), 3),
            Grant('D', ('Projects',), str(projects), 3),
            Grant('C', ('WinStyle', 'Runtime'), str(runtime), 1),
        ]
        self.files = FileBroker()
        self.registry = Registry(root / 'registry.db')
        self.addCleanup(self.registry.shutdown)
        self.audio = AudioService()
        self.windows = WindowService(clock=FixtureClock())

    def run_profile(self, mode='normal'):
        return run(self.files, self.grants, self.registry, self.audio, self.windows, mode=mode)

    def assert_services_clean(self):
        self.assertEqual(self.files.counts(), (0, 0))
        self.assertEqual(self.registry.counts(), (0, 0))
        self.assertEqual(self.audio.counts(), (0, 0, 0))
        self.assertEqual(self.windows.counts(), (0, 0, 0))
        self.assertEqual(self.windows.timer_count(), 0)

    def test_library_and_existing_services(self):
        result = self.run_profile()
        self.assert_services_clean()
        self.assertEqual(result.event_remaining, (0, 0))
        self.assertEqual((self.documents / 'project.txt').read_bytes(), b'WinStyle project')
        with wave.open(io.BytesIO(result.wav), 'rb') as audio:
            self.assertEqual(audio.readframes(32), struct.pack('<32h', *(i*97-1500 for i in range(32))) * 2)
        width, height, pixels = result.snapshot
        self.assertEqual((width, height), (8, 6))
        offset = (3 * width + 2) * 4
        self.assertEqual(pixels[offset:offset+4], bytes((0, 85, 170, 255)))

    def test_released_library_fault(self):
        with self.assertRaisesRegex(ProtocolError, r'child_status=-11\b'):
            self.run_profile('stale')
        self.assert_services_clean()

    def test_trap_while_library_loaded(self):
        with self.assertRaisesRegex(ProtocolError, r'child_status=-4\b'):
            self.run_profile('trap')
        self.assert_services_clean()

    def test_memory_and_library_policy(self):
        self.assertEqual(subprocess.run([str(CHILD), 'policy'], timeout=5).returncode, 0)

    def test_import_contract(self):
        raw = Path('build/ws09g/fixture.exe').read_bytes()
        imports = {(dll.lower(), symbol) for dll, symbol, _, _ in Image(raw).import_slots}
        self.assertEqual(imports, {(dll, symbol) for dll, symbols in LIBRARIES.items() for symbol in symbols})
        profile = prepare(raw)
        self.assertEqual(set(profile[4]), set(APIS))
        self.assertEqual(set(profile[5]), {'callback', 'thread_context_entry', 'worker_callback', 'lifecycle_entry'})
        self.assertEqual(len(set(profile[5].values())), 4)

    def test_external_path_rejected(self):
        with self.assertRaises(ValueError):
            self.run_profile('external.exe')
        self.assert_services_clean()

    def test_two_native_thread_contexts(self):
        completed = subprocess.run([str(CHILD), 'tls-only'], timeout=5)
        self.assertEqual(completed.returncode, 0)

    def test_thread_lifecycle(self):
        completed = subprocess.run([str(CHILD), 'lifecycle-only'], timeout=5)
        self.assertEqual(completed.returncode, 0)
