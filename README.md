# WinStyle — WS-03F
**Скачал → установил → запустил → пользуешься.** Будущее обновление StyleOS — «Протокол совместимости».
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md).
Ветка feature/ws03f-event-api. База WS-03E 187/187, CI 48415473743 SUCCESS. Собственный PE импортирует пять функций Win32 event API, вызовы через IAT, seccomp и отдельный брокер ResourceTable; ограниченный IPC v2 с порядковыми номерами, проверкой сеанса и очисткой. Только неназванные manual-reset события, wait(0). 13 новых тестов (ожидаемо 200), CI ещё проверить, локально не запускалось. Не полноценный sandbox или Windows runtime. [Отчёт](docs/WS03F.md). sh run.sh; sh run_sanitizers.sh. Только LPYURA2/WinStyle, StyleOS и ядро не трогать. Архивы сохранять.
