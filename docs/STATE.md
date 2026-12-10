# Состояние проекта
Принята WS-05B ef0daedac3e48ca19c0c5e2974a0618c4d17b9de, CI https://github.com/LPYURA2/WinStyle/actions/runs/48506454716 SUCCESS: 259/259, 100553 прежних fuzz, 0 неожиданных исключений; WS-01 4/4, прежние sanitizer PASS (Clang без function; не новые child). 17 ограниченных API, синтетический process context, общий PE профиль и child. Не универсальный runtime или sandbox.
WS-05A ad8b738 CI 48497295354 SUCCESS 251/251; архив main 4592decd08a8b88d8e459747f30259b7aa31b250 в archive/ws05a. Предыдущие версии в VERSIONS.md.
Следующий WS-05C feature/ws05c-dll-lifecycle: общий mapper, порядок DLL attach/detach и отказ инициализации. Целевые приложения COMPATIBILITY.md, включая классический DOOM, не проверены. Сначала самостоятельная версия, StyleOS и ядро не менять.
