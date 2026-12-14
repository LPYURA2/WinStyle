# WinStyle

Независимая штатная среда исполнения Windows-приложений рядом с .tea. Цель: скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости».

Проверенная ревизия WS-10E: 504/504 тестов, 130553 fuzz-проверки, [CI 49330435483](https://github.com/LPYURA2/WinStyle/actions/runs/49330435483). Лабораторный прототип, не готовый загрузчик произвольных EXE.

## Документация
[Проект](docs/PROJECT.md) · [Состояние](docs/STATE.md) · [Продолжение](docs/NEXT.md) · [Версии](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Совместимость](docs/COMPATIBILITY.md) · [Графика](docs/GRAPHICS.md) · [Инженерные требования](docs/ENGINEERING.md) · [Обновления](docs/UPDATES.md) · [Интеграция](docs/INTEGRATION.md) · [WinInt — предложение](docs/WININT.md).

## Испытания
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Использовать только собственные тестовые PE. Не считать текущую защиту полноценным sandbox.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Только LPYURA2/WinStyle. StyleOS и ядро не трогать. Сначала самостоятельная версия.

[Отчёт WS-10E](docs/WS10E.md). [Ограничения исполнения](docs/EXECUTION_READINESS.md). Следующий этап WS-10F — единый интерфейс лабораторных испытаний.






## Текущая ветка WS-10F
Единый интерфейс собственных испытаний: после сборки python3 -m runtime.lab_interface integration или expected-trap. 7 новых тестов (ожидаемо 511), CI pending. [Отчёт](docs/WS10F.md).
