#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws09g
d=build/ws09g
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws09g/import_stub.c -o "$d/stub.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/kernel32.dll" /implib:"$d/kernel32.lib" "$d/stub.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws09f/fixture.c -o "$d/fixture.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -Dentry=gui_entry -c ws07i/fixture.c -o "$d/gui.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -Dentry=thread_context_entry -c ws05d/fixture.c -o "$d/thread.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws09g/lifecycle_fixture.c -o "$d/lifecycle.obj"
lld-link /export:thread_context_entry /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" "$d/gui.obj" "$d/thread.obj" "$d/lifecycle.obj" "$d/kernel32.lib" build/ws06d/advapi32.lib build/ws08a/winmm.lib build/ws07i/user32.lib build/ws07i/gdi32.lib
PYTHONPATH=. python3 ws09g/embed.py
cc -pthread -DWS_CLASSES -DWS_TIMERS -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws09g ws09g/child.c -o "$d/child"
