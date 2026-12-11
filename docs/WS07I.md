# WS-07I — оконные таймеры
WindowService uses injectable monotonic_ns host clock; per-window timer ID, min 10 ms, replacement resets deadline, cancellation, destruction/session cleanup. Timer messages generated only when existing queue empty; missed intervals coalesced, nonremoved peek does not advance deadline. Restricted SetTimer/KillTimer via IPC op 53/54, only HWND/nonzero ID/null TIMERPROC, one owned PE uses class/WndProc and WM_TIMER. Tests include fake deterministic clock for PE and a separate real monotonic host test. 9 tests (expected 379), CI pending, not locally tested.
Not full Win32 timer semantics: no thread timers, TIMERPROC callbacks, blocking GetMessage, timer precision guarantee, performance measurements, shared-frame profile combined with classes, or audio. Test PE clock is synthetic; real host timing separately tested. No arbitrary EXE, not sandbox. Next multimedia/audio and runtime consolidation. StyleOS/ядро не менять.

## Приёмка
CI 48650059433 SUCCESS для f7e6049d72432bab224f784d221d1511401ce191. 379/379, все 9 новых тестов; 120553 fuzz, 0 неожиданных исключений. Ограничения остаются.
