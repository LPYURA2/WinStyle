# WinStyle — WS-06D
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [FILESYSTEM](docs/FILESYSTEM.md) · [FIRST_RELEASE](docs/FIRST_RELEASE.md).
WS-06C accepted 309/309, 110553 fuzz. WS-06D: own PE imports six restricted ADVAPI32 registry APIs, scoped persistent storage, shared bounded IPC transport, per-handle rights and cleanup. 8 new tests (expected 317), CI pending, not locally tested. No full registry or sandbox, no real StyleFS integration, no arbitrary EXE. Only LPYURA2/WinStyle. [Report](docs/WS06D.md).
