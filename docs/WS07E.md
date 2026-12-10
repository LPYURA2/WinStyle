# WS-07E — растровые блоки и сообщения
Shared WindowService.blit validates BGRX8 length, clips and copies with opaque alpha. Size lookup avoids full snapshot for SetPixel bounds. Existing USER32/GDI broker extends PeekMessageW with PM_NOREMOVE and adds BLIT IPC; existing presenter updates once per accepted block. Own second PE imports SetDIBitsToDevice, checks 4x3 block, invalid format/handle, non-removing peek, cleanup. Seven new tests (expected 354), including X server readback under Xvfb. CI pending, not locally tested.
Restricted 32-bit top-down BI_RGB, origin source zero, whole scan range, 60 pixels per IPC block; no large frame streaming, bottom-up DIB, full GDI semantics, WndProc or window classes, no GPU/audio/general runtime. Explicit test-only limit. No performance benchmark or third-party EXE. Next reusable window class/message dispatch and larger raster transport. StyleOS/ядро не менять.

## Приёмка
CI 48559658899 SUCCESS для 90f10af2e197b0a8768cf00d26ab731616dca41b. 354/354, все семь новых тестов; 120553 fuzz, 0 неожиданных исключений. Ограничения остаются.
