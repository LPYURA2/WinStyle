# WS-08A — PCM и WINMM
AudioService: per-session stream ownership, signed 16-bit little-endian PCM mono/stereo, 22050/44100/48000 Hz, bounded 64 KiB queue, trusted host_take, reset, close, cleanup. Own PE imports waveOutOpen/PrepareHeader/Write/UnprepareHeader/Reset/Close from WINMM.dll. Restricted fixed arena, WAVEFORMATEX/WAVEHDR validation, IPC v3, host capture verifies two buffers byte-for-byte in WAV. 10 tests (expected 389), CI pending, not locally tested.
Synchronous capture, not physical playback, no real timing, mixer, resampling, callbacks, WASAPI/DirectSound/ASIO/MIDI, latency or hardware tests. One stream and one prepared header in owned PE, buffer <=256 bytes, callback null only, close with prepared header rejected in this profile. Laboratory limitations not final product policy. Existing GUI/file/registry services not yet unified with audio. Not full sandbox; no arbitrary EXE. Next asynchronous playback and common runtime. StyleOS/ядро не менять.

## Приёмка
CI 48762034464 SUCCESS для f940409978570b4fd4906669f752252ae5552b85. 389/389, все 10 новых тестов; 120553 fuzz, 0 неожиданных исключений. Ограничения остаются.
