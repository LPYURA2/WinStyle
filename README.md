# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. Скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
[PROJECT](docs/PROJECT.md) · [AGENTS](AGENTS.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Целевые приложения](docs/COMPATIBILITY.md) · [Файловая архитектура](docs/FILESYSTEM.md) · [Интеграция](docs/INTEGRATION.md).
WS-06A 8b810c9cfe3eb7de1a8b47e4cf525fabf1ed7571, CI 48511881661 SUCCESS, 290/290, 110553 fuzz. Автономный файловый broker с общими реальными файлами. [Отчёт](docs/WS06A.md).
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Не полноценный sandbox. Не запускать произвольные EXE. Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать. Сначала самостоятельная версия.
