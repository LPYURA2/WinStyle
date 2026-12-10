# WinStyle — WS-05E
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [COMPATIBILITY](docs/COMPATIBILITY.md) · [FIRST_RELEASE](docs/FIRST_RELEASE.md).
WS-05D accepted 270/270, 100553 fuzz. WS-05E: restricted CreateThread, wait, exit-code and close on two precreated one-shot workers; own PE requests real callback execution. 5 new tests (expected 275), CI pending, not locally tested. No arbitrary callbacks/files, no full Windows thread runtime or sandbox. Only LPYURA2/WinStyle; no StyleOS/kernel changes. [Report](docs/WS05E.md).
