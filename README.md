# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. Скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
[PROJECT](docs/PROJECT.md) · [AGENTS](AGENTS.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Целевые приложения](docs/COMPATIBILITY.md) · [Интеграция](docs/INTEGRATION.md).
WS-05B ef0daedac3e48ca19c0c5e2974a0618c4d17b9de, CI 48506454716 SUCCESS, 259/259, 100553 прежних fuzz. Общий профиль PE и child, 17 ограниченных API на собственном PE. [Отчёт](docs/WS05B.md).
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Не полноценный sandbox. Не запускать произвольные EXE. Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать. Сначала самостоятельная версия.
