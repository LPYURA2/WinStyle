#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
d=build/ws07i
mkdir -p "$d"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws07i/user.c -o "$d/user.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/user32.dll" /implib:"$d/user32.lib" "$d/user.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws07c/gdi.c -o "$d/gdi.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/gdi32.dll" /implib:"$d/gdi32.lib" "$d/gdi.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws07i/fixture.c -o "$d/fixture.obj"
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" "$d/user32.lib" "$d/gdi32.lib"
PYTHONPATH=. python3 ws07i/embed.py
cc -DWS_CLASSES -DWS_TIMERS -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws07i -Iws03d ws07c/child.c -o "$d/child"
