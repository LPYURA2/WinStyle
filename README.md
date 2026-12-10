# WinStyle — WS-05C
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [COMPATIBILITY](docs/COMPATIBILITY.md) · [FIRST_RELEASE](docs/FIRST_RELEASE.md).
WS-05B accepted 259/259, 100553 fuzz. WS-05C: common native mapper reused from WS-04C, owned EXE/DLL graph, DllMain-like process attach/detach and rollback on failure. 5 new tests (expected 264), CI pending, not locally tested. No arbitrary EXE, no full Windows loader or sandbox. DOOM added to target matrix, not tested. Only LPYURA2/WinStyle, no StyleOS/kernel changes. [Report](docs/WS05C.md).
