# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. **Скачал → установил → запустил → пользуешься.** Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
## Единая точка входа
[PROJECT](docs/PROJECT.md) → [AGENTS](AGENTS.md) → [STATE](docs/STATE.md) → [NEXT](docs/NEXT.md).
[Концепция](docs/CONCEPT.md) · [Архитектура](docs/ARCHITECTURE.md) · [Интеграция](docs/INTEGRATION.md) · [Дорожная карта](ROADMAP.md) · [История](docs/HISTORY.md) · [Архив версий](docs/VERSIONS.md).
## Принятая база
WS-03D 69d233d78847fff90bbb08bb6f363b50629d0087, CI 48414190736 SUCCESS, 172/172, 60553 прежних fuzz. Отдельный брокер одного API на собственном PE, Linux host seccomp. [Отчёт](docs/WS03D.md).
Linux x86-64, Python 3.10+, clang, lld-link, gcc, objdump: sh run.sh; sh run_sanitizers.sh. Не полноценная песочница. Не запускать произвольные EXE.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать.
