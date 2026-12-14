"""Run the repository-built integration fixture, not user-supplied executables.

The laboratory requires a trusted checkout and trusted build artifacts.
It is not a general application launcher or an isolation boundary.
"""
import argparse
from dataclasses import asdict, dataclass, field
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import wave

from wsaudio import AudioService
from wsbroker import ProtocolError
from wsfiles import FileBroker, Grant
from wsregistry import Registry
from wswindows import WindowService
from ws09g.broker import run

SCENARIOS = ('integration', 'expected-trap')
EXPECTED_PROJECT = b'WinStyle project'
EXPECTED_AUDIO = struct.pack('<32h', *(index * 97 - 1500 for index in range(32))) * 2


class FixtureClock:
    """Deterministic GUI clock for the existing timer fixture."""

    def __init__(self):
        self.now_ns = 0

    def __call__(self):
        self.now_ns += 20_000_000
        return self.now_ns


@dataclass(frozen=True)
class LabReport:
    scenario: str
    passed: bool
    requests: int | None
    checks: tuple[tuple[str, bool], ...]
    detail: str | None
    external_execution_allowed: bool = field(default=False, init=False)


def _output_checks(result, documents):
    with wave.open(io.BytesIO(result.wav), 'rb') as audio:
        audio_matches = (
            audio.getframerate() == 44100
            and audio.getnchannels() == 2
            and audio.getsampwidth() == 2
            and audio.getnframes() == 32
            and audio.readframes(32) == EXPECTED_AUDIO
        )
    width, height, pixels = result.snapshot
    offset = (3 * width + 2) * 4
    return (
        ('project_content', (documents / 'project.txt').read_bytes() == EXPECTED_PROJECT),
        ('audio_capture', audio_matches),
        ('window_snapshot', (width, height) == (8, 6)
         and pixels[offset:offset + 4] == bytes((0, 85, 170, 255))),
        ('event_cleanup', result.event_remaining == (0, 0)),
    )


def run_scenario(scenario):
    if scenario not in SCENARIOS:
        raise ValueError('unknown laboratory scenario')
    checks = ()
    requests = None
    detail = None
    with tempfile.TemporaryDirectory(prefix='winstyle-lab-') as temporary:
        root = Path(temporary)
        documents, projects, runtime = (root / name for name in ('Documents', 'Projects', 'Runtime'))
        for directory in (documents, projects, runtime):
            directory.mkdir()
        (projects / 'native.txt').write_bytes(b'native file')
        (runtime / 'engine.dll').write_bytes(b'engine')
        grants = [
            Grant('C', ('Documents',), str(documents), 3),
            Grant('D', ('Projects',), str(projects), 3),
            Grant('C', ('WinStyle', 'Runtime'), str(runtime), 1),
        ]
        files = FileBroker()
        registry = Registry(root / 'registry.db')
        audio = AudioService()
        windows = WindowService(clock=FixtureClock())
        try:
            try:
                result = run(files, grants, registry, audio, windows,
                             mode='normal' if scenario == 'integration' else 'trap')
                requests = result.requests
                if scenario == 'integration':
                    checks = (('fixture_completed', True),) + _output_checks(result, documents)
                else:
                    checks = (('expected_trap', False),)
                    detail = 'fixture unexpectedly completed'
            except (ProtocolError, OSError, wave.Error) as error:
                detail = str(error)
                checks = (('expected_trap', isinstance(error, ProtocolError)
                           and detail.endswith('child_status=-4')), ) if scenario == 'expected-trap' else (
                    ('fixture_completed', False),)
            checks += (
                ('file_cleanup', files.counts() == (0, 0)),
                ('registry_cleanup', registry.counts() == (0, 0)),
                ('audio_cleanup', audio.counts() == (0, 0, 0)),
                ('window_cleanup', windows.counts() == (0, 0, 0)),
                ('timer_cleanup', windows.timer_count() == 0),
            )
        finally:
            registry.shutdown()
    checks += (('temporary_directory_removed', not root.exists()),)
    return LabReport(scenario, all(value for _, value in checks), requests, checks, detail)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', choices=SCENARIOS)
    arguments = parser.parse_args(argv)
    try:
        report = run_scenario(arguments.scenario)
        print(json.dumps(asdict(report), indent=2))
        return 0 if report.passed else 1
    except (OSError, ProtocolError) as error:
        print(json.dumps(asdict(LabReport(arguments.scenario, False, None, (), str(error))), indent=2))
        return 1


if __name__ == '__main__':
    sys.exit(main())
