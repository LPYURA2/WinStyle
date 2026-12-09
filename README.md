# WinStyle — WS-03D
**Скачал → установил → запустил → пользуешься.** Будущее обновление StyleOS — «Протокол совместимости».
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md).
Ветка feature/ws03d-broker. База WS-03C 160/160, CI 48413498516 SUCCESS. Отдельный Python broker и ограниченный PE child, IPC через stdin/stdout, 12-байтовый протокол с magic/version/op, только GET_PID, идентичность берётся из Popen.pid. Проверки таймаута, коротких и неверных кадров, завершения и лишнего вывода. 12 новых тестов, ожидаемо 172. CI не подтверждён; локально не запускалось. Не полноценная песочница. [Отчёт](docs/WS03D.md). sh run.sh; sh run_sanitizers.sh. Только LPYURA2/WinStyle, StyleOS и ядро не трогать. Архивы сохранять.
