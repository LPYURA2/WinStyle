"""WS-09E: fixed, repository-built DLL lifecycle profile."""
from pathlib import Path
from ws09d.broker import _run_owned_profile

CHILD = Path(__file__).resolve().parents[1] / 'build/ws09e/child'
MODES = ('normal', 'trap', 'readonly', 'released', 'stale')


def run(files, grants, registry, sound, windows, user='Alice', app='App', mode='normal'):
    return _run_owned_profile(
        CHILD, MODES, files, grants, registry, sound, windows, user, app, mode
    )
