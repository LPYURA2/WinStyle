# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. Скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
[PROJECT](docs/PROJECT.md) · [AGENTS](AGENTS.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Целевые приложения](docs/COMPATIBILITY.md) · [Файловая архитектура](docs/FILESYSTEM.md) · [Интеграция](docs/INTEGRATION.md).
WS-06C 9c97971032e7bb9536614c472af4d89e8ab6baac, CI 48521522039 SUCCESS, 309/309, 110553 fuzz. Unicode file API и постоянное scoped registry storage. [Отчёт](docs/WS06C.md).
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Не полноценный sandbox. Не запускать произвольные EXE. Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать. Сначала самостоятельная версия.
