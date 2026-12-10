# WS-07A — совместная работа файлов и реестра
Общие C headers runtime/file_api.h и runtime/registry_api.h используются прежними probes и новым combined child. runtime/profile.py проверяет точный набор импортов по библиотекам и отдельные IAT terminators. Один собственный PE импортирует KERNEL32/ADVAPI32, сохраняет обычный файл и scoped registry value; единая IPC sequence и supervisor, backend sessions переиспользованы; типизированные public handles (2*backend ID+tag), межтиповые операции отклоняются, общий cleanup. 6 новых тестов (ожидаемо 323), CI не проверен, локально не запускалось.
Ограничения прежних file/registry API остаются; общая сессия только file/registry, не объединены events/threads/memory/DLL. Нет транзакции между файлом и реестром, полноценного sandbox или стороннего EXE. Registry adapter использует общий file transport, может менять last_error при отказе (требуется разделить в будущем). Только собственные fixtures. Далее графическая служба и общий runtime. StyleOS/ядро не менять.

## Приёмка
CI 48527802599 SUCCESS для 3b0c0c6d74fda82c8bd7c797f2f0e068b672b978. 323/323, все 6 новых тестов; 110553 fuzz, 0 неожиданных исключений. Ограничения остаются.
