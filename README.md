# WinStyle — WS-05B
Скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости».
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Целевые приложения](docs/COMPATIBILITY.md).
Ветка feature/ws05b-process-context. База WS-05A 251/251, CI 48497295354 SUCCESS. Один общий C child, общий build-time profile, 17 ограниченных API на собственном PE, синтетический process context, GetLastError/SetLastError, UTF-16 command line и имя образа. 8 новых тестов (ожидаемо 259), CI ещё проверить, локально не запускалось. Не полноценный Windows process context или sandbox. [Отчёт](docs/WS05B.md). Только LPYURA2/WinStyle; StyleOS и ядро не трогать. Архивы сохранять.
