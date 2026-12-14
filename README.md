# WinStyle

Независимая штатная среда исполнения Windows-приложений рядом с .tea. Цель: скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости».

Проверенная ревизия WS-10D: 494/494 тестов, 130553 fuzz-проверки, [CI 49329027601](https://github.com/LPYURA2/WinStyle/actions/runs/49329027601). Лабораторный прототип, не готовый загрузчик произвольных EXE.

## Документация
[Проект](docs/PROJECT.md) · [Состояние](docs/STATE.md) · [Продолжение](docs/NEXT.md) · [Версии](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Совместимость](docs/COMPATIBILITY.md) · [Графика](docs/GRAPHICS.md) · [Инженерные требования](docs/ENGINEERING.md) · [Обновления](docs/UPDATES.md) · [Интеграция](docs/INTEGRATION.md) · [WinInt — предложение](docs/WININT.md).

## Испытания
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Использовать только собственные тестовые PE. Не считать текущую защиту полноценным sandbox.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Только LPYURA2/WinStyle. StyleOS и ядро не трогать. Сначала самостоятельная версия.

[Отчёт WS-10D](docs/WS10D.md). Следующий этап WS-10E — самостоятельная статическая диагностика и аудит готовности.





## Текущая ветка WS-10E
Статический CLI: python3 -m runtime.inspection_cli EXE --dll NAME=PATH. Только диагностика. 10 новых тестов (ожидаемо 504), CI pending. [Отчёт](docs/WS10E.md) · [Ограничения исполнения](docs/EXECUTION_READINESS.md).
