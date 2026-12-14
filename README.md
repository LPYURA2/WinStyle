# WinStyle

Независимая штатная среда исполнения Windows-приложений рядом с .tea. Цель: скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости».

Текущая проверенная ревизия WS-09F: 445/445 тестов, 130553 fuzz-проверки, [CI 49319813271](https://github.com/LPYURA2/WinStyle/actions/runs/49319813271). Лабораторный прототип, не готовый загрузчик произвольных EXE.

## Документация
[Проект](docs/PROJECT.md) · [Состояние](docs/STATE.md) · [Продолжение](docs/NEXT.md) · [Версии](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Совместимость](docs/COMPATIBILITY.md) · [Инженерные требования](docs/ENGINEERING.md) · [Обновления](docs/UPDATES.md) · [Интеграция](docs/INTEGRATION.md) · [WinInt — предложение](docs/WININT.md).

## Испытания
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Использовать только собственные тестовые PE. Не считать текущую защиту полноценным sandbox.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Только LPYURA2/WinStyle. StyleOS и ядро не трогать. Сначала самостоятельная версия.

[Отчёт WS-09F](docs/WS09F.md) · [Ускоренная графика](docs/GRAPHICS.md). Следующий этап: WS-09G, жизненный цикл потоков.

## Текущая ветка WS-09G
Общий runtime, ограниченный lifecycle потоков, 56 API, 8 новых тестов (ожидаемо 453). CI pending, локально не проверено. [Отчёт](docs/WS09G.md).
