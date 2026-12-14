# WS-09D — events in unified runtime
Reuse ResourceTable. Manual reset unnamed events with nonblocking wait, separate high-bit tagged handles, strict IPC and cleanup. Owned PE holds event across GUI execution and verifies close/release. 11 new tests expected 431; CI pending, not locally tested. DLL integration deferred after source transformation check failed before commit. No dynamic threads or arbitrary EXE. Main remains WS-09B: promotion of WS-09C acceptance commit 58eae2fbf387884cadbefa212b179d35c9b444f0 failed with connector error; archive/ws09b verified. Continue from branch, verify both acceptance commits before fast-forward; no force. StyleOS/kernel untouched.

## Первая проверка и исправление
CI 48768969086: 430/431, единственная ошибка normal fixture: truncated packet. Возможная причина — 64-request global budget exhausted after event integration; пока не подтверждена. WS-09D uses bounded 128 total requests; earlier profiles retain 64 via overridable request_limit, backend limits unchanged. Added explicit child exit diagnostics and request-limit regression. No disabled assertions. Expected 432 tests. Full CI required. Engineering/provenance policy and future WinInt proposal documented; not a legal audit.

## Приёмка
CI 49286422577 SUCCESS для 45bb802c3e4ab65eeb92624b53ff37c827c3734c. 432/432, 130553 fuzz, zero unexpected exceptions. Исправление подтверждено; первопричина первоначального truncated packet отдельно не измерялась. WS-09C продвижение восстановлено, archive/ws09c проверен. Ограничения остаются.
