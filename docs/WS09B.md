# WS-09B — unified GUI runtime
Shared runtime/gui_api.h used by existing GUI profiles and combined child. Own PE links the existing window-class/timer fixture alongside the file/registry/audio fixture, using disjoint buffers in the same process. Five DLL import groups, 34 restricted API functions, existing backend sessions reused with one global IPC sequence. GUI handles tagged separately from file/registry/audio, translate HWND in messages and both HWND/DC arguments on ReleaseDC, remove stale DC handles on destruction. Host injects deterministic input and tests pixel snapshot, timer callback, file, registry and exact PCM capture, partial-init rollback and crash cleanup of four services. 6 new tests (expected 411), CI pending, not locally tested.
Not general Windows loader, no arbitrary EXE or full isolation. Combined GUI uses headless surface and synthetic clock/input, not X11 presenter or shared frame profile; audio is synchronous WAV capture. Existing memory/process/thread/DLL probes not yet combined. Modularity/updates per UPDATES.md, audio dependency per AUDIO.md. StyleOS/ядро не менять.

## Исправление первой приёмки
CI 48765121770: 410/411, один ERROR в test_real_pe_four_services, NameError: selectors not defined на проверке EOF после успешного выхода child. Добавлен отсутствующий импорт; проверка лишнего вывода и все assertions сохранены. Повторный полный CI обязателен. Fuzz/sanitizer в первом запуске после ошибки не выполнялись.

## Приёмка
CI 48765767249 SUCCESS для d5c2aa0bb33ecea71ed64eb124a706bbbdac12ef. 411/411, все 6 новых тестов; 130553 fuzz, 0 неожиданных исключений. Ограничения остаются.
