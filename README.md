# WinStyle — WS-05D
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [COMPATIBILITY](docs/COMPATIBILITY.md) · [FIRST_RELEASE](docs/FIRST_RELEASE.md).
WS-05C accepted 264/264, 100553 fuzz. WS-05D: shared thread-local error, TLS allocation/get/set/free, actual two host-created threads executing one owned PE, per-thread syscall filter. 6 new tests (expected 270), CI pending, not locally tested. No CreateThread, no arbitrary EXE, no full Windows loader or sandbox. Only LPYURA2/WinStyle, no StyleOS/kernel changes. [Report](docs/WS05D.md).
