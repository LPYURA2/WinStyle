# WinStyle
Независимая штатная среда Windows-приложений рядом с .tea. **Скачал → установил → запустил → пользуешься.** Будущее обновление StyleOS — «Протокол совместимости». Пока лабораторный прототип.
## Единая точка входа
[PROJECT](docs/PROJECT.md) → [AGENTS](AGENTS.md) → [STATE](docs/STATE.md) → [NEXT](docs/NEXT.md).
[Концепция](docs/CONCEPT.md) · [Архитектура](docs/ARCHITECTURE.md) · [Интеграция](docs/INTEGRATION.md) · [Дорожная карта](ROADMAP.md) · [История](docs/HISTORY.md) · [Архив версий](docs/VERSIONS.md).
## Принятая база
WS-03F 4c8a312070cf4e57b1cb8196b11b8ec17cc5e245, CI 48416271278 SUCCESS, 200/200, 80553 fuzz-входа/операции. Собственный PE вызывает пять ограниченных Win32 event API через IAT, IPC v2 и отдельный брокер. [Отчёт](docs/WS03F.md).
Linux x86-64, Python 3.10+, clang, lld-link, gcc, objdump: sh run.sh; sh run_sanitizers.sh. Не полноценная песочница. Не запускать произвольные EXE.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Перед обновлением main архивировать прежнюю вершину. Только LPYURA2/WinStyle; StyleOS и ядро не трогать.
