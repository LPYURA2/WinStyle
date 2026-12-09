# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. **Скачал → установил → запустил → пользуешься.** Будущее обновление StyleOS: **«Протокол совместимости»**. Пока лабораторный прототип.
## Единая точка входа
[PROJECT](docs/PROJECT.md) → [AGENTS](AGENTS.md) → [STATE](docs/STATE.md) → [NEXT](docs/NEXT.md).
[Концепция](docs/CONCEPT.md) · [Архитектура](docs/ARCHITECTURE.md) · [Интеграция](docs/INTEGRATION.md) · [Дорожная карта](ROADMAP.md) · [История](docs/HISTORY.md) · [Архив версий](docs/VERSIONS.md).
## Принятая база
WS-03B ea58d9a45b91cbce8aec96d18b3ab52f90192a0d, CI 45998261814 SUCCESS, 150/150, 60553 прежних fuzz. Первый контролируемый Win32 API GetCurrentProcessId на собственном PE, через IAT и ms_abi. [Отчёт](docs/WS03B.md).
Linux x86-64, Python 3.10+, clang, lld-link, gcc, objdump: sh run.sh; sh run_sanitizers.sh. Не sandbox, не запуск произвольных EXE.
Main — проверенный код, archive/ — сохранённые версии, feature/ — разработка. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать.
