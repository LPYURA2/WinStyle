# WS-07C — ограниченные USER32/GDI32 API
Собственный PE импортирует CreateWindowExW, ShowWindow, GetDC, ReleaseDC, PeekMessageW, DestroyWindow из USER32, SetPixel из GDI32. Общий профиль PE и bounded IPC v3, WindowService WS-07B; HWND и DC разные типы, session owner, cleanup. Тестовый trusted host вводит фокус, клавиатуру и мышь; PE получает сообщения через PeekMessageW; пиксельный буфер проверяется побайтно до уничтожения окна. 7 новых тестов (ожидаемо 342), CI не проверен, локально не запускалось.
Только predefined STATIC class, style=0, фиксированные параметры, простейший SetPixel, no WndProc, RegisterClass, DispatchMessage, real paint/DC semantics, PM_NOREMOVE, видимое окно, GPU/DirectX/audio. Input scripted by trusted host, not real user input. Test snapshot uses full buffer even for pixel boundary check (inefficient). No common file/registry/GUI runtime yet; not sandbox, no arbitrary EXE. Next host window adapter, message loop and graphics primitives. StyleOS/ядро не менять.

## Приёмка
CI 48557096899 SUCCESS для 7134fc9c4287baa11f8f5e5620147d2689159415. 342/342, все 7 новых тестов; 120553 fuzz, 0 неожиданных исключений. Ограничения остаются.
