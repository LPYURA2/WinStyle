# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. **Скачал → установил → запустил → пользуешься.** Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
## Единая точка входа
[PROJECT](docs/PROJECT.md) → [AGENTS](AGENTS.md) → [STATE](docs/STATE.md) → [NEXT](docs/NEXT.md).
[Концепция](docs/CONCEPT.md) · [Архитектура](docs/ARCHITECTURE.md) · [Интеграция](docs/INTEGRATION.md) · [Дорожная карта](ROADMAP.md) · [История](docs/HISTORY.md) · [Архив версий](docs/VERSIONS.md).
## Принятая база
WS-03E 8587e9f5fc3ac6ad9de52522b5057fd910de0756, CI 48415473743 SUCCESS, 187/187, 80553 fuzz-входа/операции. Статическая PE-модель, собственные PE probes, broker одного API, отдельная модель таблицы дескрипторов. [Отчёт](docs/WS03E.md).
Linux x86-64, Python 3.10+, clang, lld-link, gcc, objdump: sh run.sh; sh run_sanitizers.sh. Не полноценная песочница. Не запускать произвольные EXE.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать.
