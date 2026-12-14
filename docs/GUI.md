# Графическая архитектура WinStyle
Цель: Windows-приложения отображаются рядом с родными .tea на общем рабочем столе StyleOS. Не создавать отдельную Windows VM, контейнер, desktop или независимую пользовательскую сессию. Будущий host adapter передаёт оконные поверхности, заголовок, состояние окна и доверенные события ввода в нативный оконный менеджер. Приложение использует Windows API; разрешения, фокус и композиция контролируются системным хостом. Не менять StyleOS до отдельной авторизации.
WS-07B: автономная headless служба на Linux; CPU BGRA8 поверхности, окно, сообщения, ownership, focus/input, resize, cleanup. Нет видимого native window, USER32/GDI вызовов, GPU, звука или DirectX; не готовая совместимость. Будущая графика: USER32 window class/callback/message pump, GDI drawing, host surface adapter, затем ускоренные API и мультимедиа. Системные ограничения WS-07B лабораторные, не окончательные. Не выдавать доступ к trusted host input entry points из гостевого IPC.

WS-07D: предлагаемый автономный Tk/X11 presenter и Xvfb test acceptance; X11 не является будущей зависимостью StyleOS. Реальный host adapter для StyleOS только после согласования.

## Долгосрочная ускоренная графика
См. GRAPHICS.md: Direct3D, OpenGL/Vulkan, GPU compute и аппаратное ускорение через host adapter; не дублировать драйверы StyleOS. Реализация и выбор backend ещё не утверждены.
