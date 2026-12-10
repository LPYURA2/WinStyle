# WS-07B — автономная графическая служба
wswindows.WindowService: session-owned windows, bounded CPU BGRA8 surfaces, clipping, resize preserving intersection, immutable trusted snapshots, coalesced paint message, trusted focus/key/mouse/close events, atomic queue budget checks and cleanup. 12 new tests (expected 335), 10000 deterministic fuzz operations; CI pending, not locally tested. GUI.md defines common native desktop goal.
Не настоящий USER32/GDI, нет видимых окон, PE integration, оконных классов/WndProc, Win32 message semantics, compositor, GPU/DirectX/audio. Host-only methods are trust-boundary design, not enforced IPC isolation yet. Limits 4096 side/64MiB/256 windows/256 queue are laboratory budgets. Headless backend is not a separate Windows desktop. Далее собственный PE и графические Windows API, затем реальный host window adapter. Не запускать неизвестные EXE. StyleOS/ядро не менять.

## Приёмка
CI 48532417862 SUCCESS для 83c51011a4f44ff756ad6224087d630a0111921a. 335/335, все 12 новых тестов; 120553 fuzz, 0 неожиданных исключений. Window fuzz 6998 accepted/3002 rejected. Ограничения остаются.
