# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. Скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
[PROJECT](docs/PROJECT.md) · [AGENTS](AGENTS.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Целевые приложения](docs/COMPATIBILITY.md) · [Интеграция](docs/INTEGRATION.md).
WS-05A ad8b738c90959c4a20d7404f772a91d16c40dfbd, CI 48497295354 SUCCESS, 251/251, 100553 прежних fuzz. Общие C модули памяти, событий, DLL; 12 ограниченных API в одном собственном PE, отдельный broker. [Отчёт](docs/WS05A.md).
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Не полноценный sandbox. Не запускать произвольные EXE. Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать. Сначала самостоятельная версия.
