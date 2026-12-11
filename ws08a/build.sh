#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws08a
d=build/ws08a
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws08a/import_stub.c -o "$d/import_stub.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/winmm.dll" /implib:"$d/winmm.lib" "$d/import_stub.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws08a/fixture.c -o "$d/fixture.obj"
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" "$d/winmm.lib"
PYTHONPATH=. python3 ws08a/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws08a -Iws03d ws08a/child.c -o "$d/child"
