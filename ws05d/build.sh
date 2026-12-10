#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws05d
d=build/ws05d
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05d/import_stub.c -o "$d/import_stub.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/kernel32.dll" /implib:"$d/kernel32.lib" "$d/import_stub.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05d/fixture.c -o "$d/fixture.obj"
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" "$d/kernel32.lib"
PYTHONPATH=. python3 ws05d/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -pthread -Ibuild/ws05d -Iws03c ws05d/child.c -o "$d/child"
