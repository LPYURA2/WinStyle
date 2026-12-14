#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws09f
d=build/ws09f
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws09f/import_stub.c -o "$d/stub.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/kernel32.dll" /implib:"$d/kernel32.lib" "$d/stub.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws09f/fixture.c -o "$d/fixture.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -Dentry=gui_entry -c ws07i/fixture.c -o "$d/gui.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -Dentry=thread_context_entry -c ws05d/fixture.c -o "$d/thread.obj"
lld-link /export:thread_context_entry /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" "$d/gui.obj" "$d/thread.obj" "$d/kernel32.lib" build/ws06d/advapi32.lib build/ws08a/winmm.lib build/ws07i/user32.lib build/ws07i/gdi32.lib
PYTHONPATH=. python3 ws09f/embed.py
cc -pthread -DWS_CLASSES -DWS_TIMERS -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws09f ws09f/child.c -o "$d/child"
