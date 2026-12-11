# WS-08B — host mixer and audio sink contract
Trusted host mixer for AudioService streams, fixed output sample rate with explicit rejection of mismatches, mono/stereo signed 16-bit PCM, per-stream Q15 gain/mute, accumulation and saturation, silence on underrun, stream cleanup, bounded block size and MemorySink backpressure. 10 tests (expected 399), 10000 deterministic fuzz operations; CI pending, not locally tested.
No real hardware output, resampler, scheduling thread, asynchronous WINMM completion or latency measurements; MemorySink is not a Linux device. Mixer uses service-private locks and stream registry for atomic render; future public host capability contract should replace this coupling. render consumes inputs before sink submission; caller must retain rejected Block and retry, not render again. No physical playback or FL Studio/DOOM claims. StyleOS has no audio yet; follow AUDIO.md and owner-approved sequencing. Next host sink/async playback or common runtime. StyleOS/ядро не менять.

## Приёмка
CI 48762847768 SUCCESS для 80afa02f41de06474fca65920f10bc9d4c8594e0. 399/399, все 10 новых тестов; 130553 fuzz, 0 неожиданных исключений. Ограничения остаются.
