#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws05e
d=build/ws05e
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05e/import_stub.c -o "$d/import_stub.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/kernel32.dll" /implib:"$d/kernel32.lib" "$d/import_stub.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05e/fixture.c -o "$d/fixture.obj"
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" "$d/kernel32.lib"
PYTHONPATH=. python3 ws05e/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -pthread -Ibuild/ws05e -Iws03c ws05e/child.c -o "$d/child"
