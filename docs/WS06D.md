# WS-06D — Windows registry API
Собственный PE импортирует RegCreateKeyExW, RegOpenKeyExW, RegSetValueExW, RegQueryValueExW, RegDeleteValueW, RegCloseKey из build-only ADVAPI32 import library. Общий профиль PE допускает явно выбранную библиотеку, kernel32 остаётся default. Отдельная registry session с trusted user/app identity, access mask 1/3, проверкой handle owner, strict UTF-16, typed data, отдельным broker и общим bounded pipe transport WS-06B. Проверки persistence после закрытия DB/повторного запуска PE, crash cleanup, read-only handle, изоляция scope, size query/ERROR_MORE_DATA. 8 новых тестов (ожидаемо 317), CI не проверен, локально не запускалось.
Ограничения: только HKCU и плоские scoped keys, нет HKLM, nested HKEY, настоящей иерархии Windows, enumeration, полноценного SAM/ACL, disposition output, notification, registry view, полного error mapping. Имена в образе собственного EXE, буферы в dedicated arena, IPC 256 bytes, set payload 128 bytes, query max 256. Реестр не объединён с file/event runtime, не sandbox. Не запускать неизвестные EXE. StyleOS/ядро не менять. Далее общий broker/ресурсные типы, файловые операции, подготовка GUI и аудита изоляции.

## Исправление CI
Первичная сборка 48523614272 завершилась ошибкой: оставалась ссылка на last_error из file API. Для registry RPC ошибка транспорта теперь возвращает LSTATUS 31 и устанавливает broken, а не сообщает успех. Исправленная версия требует повторного полного CI.

## Приёмка
CI 48526774614 SUCCESS для 0de9ca3e37d4c0a14267925e0cea4703ba662627. 317/317, все 8 новых тестов; 110553 fuzz, 0 неожиданных исключений. Ограничения остаются.
