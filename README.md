# WinStyle — WS-04D
Скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости».
[PROJECT](docs/PROJECT.md) · [STATE](docs/STATE.md) · [NEXT](docs/NEXT.md) · [VERSIONS](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Целевые приложения](docs/COMPATIBILITY.md).
Ветка feature/ws04d-dynamic-dll. База WS-04C 233/233, CI 48421259650 SUCCESS. Ограниченные LoadLibraryA/GetProcAddress/FreeLibrary для собственной заранее встроенной DLL, поиск по имени/ordinal, refcount, активация/деактивация code page, seccomp exact NONE/RX. 8 новых тестов (ожидаемо 241), CI ещё проверить, локально не запускалось. Не универсальный runtime loader и не sandbox. [Отчёт](docs/WS04D.md). Только LPYURA2/WinStyle; StyleOS и ядро не трогать. Архивы сохранять.
