# WinStyle — WS-06B
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [FILESYSTEM](docs/FILESYSTEM.md) · [FIRST_RELEASE](docs/FIRST_RELEASE.md).
WS-06A accepted 290/290, 110553 fuzz. WS-06B: owned PE uses seven restricted file/error APIs through IPC v3 and FileBroker on ordinary host files; two granted roots, read/write/seek/flush/close, session cleanup. 8 new tests (expected 298), CI pending, not locally tested. No separate filesystem, no real StyleFS integration, no arbitrary EXE. Only LPYURA2/WinStyle. [Report](docs/WS06B.md).
