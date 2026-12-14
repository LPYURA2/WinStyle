#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh ws01/run.sh
mkdir -p build
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/dependency.c -o build/dependency.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/dependency.dll /implib:build/dependency.lib build/dependency.obj
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/import_reloc.c -o build/import_reloc.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /machine:x64 /dynamicbase /out:build/import_reloc.exe build/import_reloc.obj build/dependency.lib
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/export_cases.dll /def:tests/exports.def build/dependency.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/cycle.dll /def:tests/cycle.def build/dependency.obj
# Own DLL that imports another DLL, and an EXE importing that DLL.
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/bridge.c -o build/bridge.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /base:0x180100000 /out:build/bridge.dll /implib:build/bridge.lib build/bridge.obj build/dependency.lib
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/bridge_root.c -o build/bridge_root.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /machine:x64 /out:build/bridge_root.exe build/bridge_root.obj build/bridge.lib
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/chain.dll /def:tests/chain.def build/dependency.obj
# Bootstrap B's import library, then link real A <-> B, without executing either.
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/ring_b_stub.c -o build/ring_b_stub.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /base:0x180300000 /out:build/ring_b.dll /implib:build/ring_b.lib build/ring_b_stub.obj
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/ring_a.c -o build/ring_a.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /base:0x180200000 /out:build/ring_a.dll /implib:build/ring_a.lib build/ring_a.obj build/ring_b.lib
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/ring_b.c -o build/ring_b.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /base:0x180300000 /out:build/ring_b.dll /implib:build/ring_b.lib build/ring_b.obj build/ring_a.lib
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c tests/ring_root.c -o build/ring_root.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /machine:x64 /out:build/ring_root.exe build/ring_root.obj build/ring_a.lib
sh ws03a/build.sh
sh ws03b/build.sh
sh ws03c/build.sh
sh ws03d/build.sh
sh ws03f/build.sh
sh ws04b/build.sh
sh ws04c/build.sh
sh ws04d/build.sh
sh ws05a/build.sh
sh ws05b/build.sh
sh ws05c/build.sh
sh ws05d/build.sh
sh ws05e/build.sh
sh ws06b/build.sh
sh ws06d/build.sh
sh ws07a/build.sh
sh ws07c/build.sh
sh ws07e/build.sh
sh ws07f/build.sh
sh ws07g/build.sh
sh ws07h/build.sh
sh ws07i/build.sh
sh ws08a/build.sh
sh ws09a/build.sh
sh ws09b/build.sh
sh ws09c/build.sh
sh ws09d/build.sh
sh ws09e/build.sh
sh ws09f/build.sh
sh ws09g/build.sh
cc -std=c11 -O2 -Wall -Wextra -Werror tests/wire_contract.c -o build/wire_contract
cc -std=gnu11 -O2 -Wall -Wextra -Werror tests/native_transport.c -o build/native_transport
python3 -m unittest discover -s tests -v
python3 tests/fuzz.py
python3 tests/fuzz_exports.py
python3 tests/fuzz_models.py
python3 tests/fuzz_bind.py
python3 tests/fuzz_resources.py
python3 tests/fuzz_memory_ipc.py
python3 tests/fuzz_file_paths.py
python3 tests/fuzz_windows.py
python3 tests/fuzz_audio_mixer.py
