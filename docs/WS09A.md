# WS-09A — объединение file/registry/audio
Reuse runtime/file_api.h, registry_api.h, audio_api.h. One owned PE imports 20 APIs from KERNEL32, ADVAPI32 and WINMM; unified IPC sequence and typed public handles (4*backend ID+tag), separate error return domains, partial-init rollback and cleanup on crash. Existing backend dispatch reused; real shared files, scoped registry and byte-exact PCM WAV capture. 6 tests (expected 405), CI pending, not locally tested.
Audio remains synchronous capture, not mixer playback, not physical output. Restricted fixed PE and arena profiles, not general loader or full sandbox. GUI, events, threads, memory and DLL lifecycle not yet combined. No cross-service transaction. Next consolidate GUI and memory/process API, then general loader and isolation review. StyleOS audio dependency per AUDIO.md; no changes to OS/kernel.

## Приёмка
CI 48763936205 SUCCESS для 270af69b4d2c57159b5f710f2fbdda00d14c7357. 405/405, все 6 новых тестов; 130553 fuzz, 0 неожиданных исключений. Ограничения остаются.
