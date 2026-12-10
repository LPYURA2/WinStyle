# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. Скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
[PROJECT](docs/PROJECT.md) · [AGENTS](AGENTS.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Целевые приложения](docs/COMPATIBILITY.md) · [Интеграция](docs/INTEGRATION.md).
WS-05D 7f750f6bd1e1fc9564f112e9c0c95fe8719e55c2, CI 48509279190 SUCCESS, 270/270, 100553 прежних fuzz. Два реальных host threads исполняют собственный PE, TLS и per-thread last_error, индивидуальный syscall filter. [Отчёт](docs/WS05D.md).
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Не полноценный sandbox. Не запускать произвольные EXE. Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать. Сначала самостоятельная версия.
