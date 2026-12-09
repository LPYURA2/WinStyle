# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. **Скачал → установил → запустил → пользуешься.** Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
## Единая точка входа
[PROJECT](docs/PROJECT.md) → [AGENTS](AGENTS.md) → [STATE](docs/STATE.md) → [NEXT](docs/NEXT.md).
[Концепция](docs/CONCEPT.md) · [Архитектура](docs/ARCHITECTURE.md) · [Интеграция](docs/INTEGRATION.md) · [Дорожная карта](ROADMAP.md) · [История](docs/HISTORY.md) · [Архив версий](docs/VERSIONS.md).
## Принятая база
WS-03C fa6fc63faa62b2a1c9cacd89fca085c034707609, CI 48413498516 SUCCESS, 160/160 и 60553 прежних fuzz. Linux host seccomp на собственном PE, один Win32 API. [Отчёт](docs/WS03C.md). Не полноценная песочница.
Linux x86-64, Python 3.10+, clang, lld-link, gcc, objdump: sh run.sh; sh run_sanitizers.sh. Не запускать произвольные EXE.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать.
