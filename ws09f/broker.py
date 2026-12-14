"""WS-09F: fixed, repository-built thread context profile."""
from pathlib import Path
from ws09d.broker import _run_owned_profile

CHILD = Path(__file__).resolve().parents[1] / 'build/ws09f/child'
MODES = ('normal', 'trap', 'readonly', 'released', 'stale')


def run(files, grants, registry, sound, windows, user='Alice', app='App', mode='normal'):
    return _run_owned_profile(
        CHILD, MODES, files, grants, registry, sound, windows, user, app, mode
    )
