# WinStyle

Независимая штатная среда исполнения Windows-приложений рядом с .tea. Цель: скачал → установил → запустил → пользуешься. Будущее обновление StyleOS — «Протокол совместимости».

Проверенная ревизия WS-11D: 541/541 тестов, 130553 fuzz-проверки, [CI 49342626660](https://github.com/LPYURA2/WinStyle/actions/runs/49342626660). Лабораторный прототип, не готовый загрузчик произвольных EXE.

## Документация
[Проект](docs/PROJECT.md) · [Состояние](docs/STATE.md) · [Продолжение](docs/NEXT.md) · [Версии](docs/VERSIONS.md) · [Первая версия](docs/FIRST_RELEASE.md) · [Совместимость](docs/COMPATIBILITY.md) · [Графика](docs/GRAPHICS.md) · [Инженерные требования](docs/ENGINEERING.md) · [Обновления](docs/UPDATES.md) · [Интеграция](docs/INTEGRATION.md) · [WinInt — предложение](docs/WININT.md).

## Испытания
Linux x86-64: sh run.sh; sh run_sanitizers.sh. Использовать только собственные тестовые PE. Не считать текущую защиту полноценным sandbox.
Main — проверенная база, archive/ — прежние версии, feature/ — этапы. Только LPYURA2/WinStyle. StyleOS и ядро не трогать. Сначала самостоятельная версия.

[Отчёт WS-10E](docs/WS10E.md). [Ограничения исполнения](docs/EXECUTION_READINESS.md). [Отчёт WS-10F](docs/WS10F.md). [Отчёт WS-11A](docs/WS11A.md). [Отчёт WS-11B](docs/WS11B.md). [Отчёт WS-11C](docs/WS11C.md). [Отчёт WS-11D](docs/WS11D.md). Следующий этап WS-11E — независимая таблица привязок API.

## Текущая ветка WS-11E
Общий реестр 56 API bindings, используемый C-кодом и проверяемый при сборке PE. 7 новых тестов (ожидаемо 548), CI pending. [Отчёт](docs/WS11E.md).
