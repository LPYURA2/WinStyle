#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws06d
d=build/ws06d
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws06d/import_stub.c -o "$d/import_stub.obj"
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:"$d/advapi32.dll" /implib:"$d/advapi32.lib" "$d/import_stub.obj"
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws06d/fixture.c -o "$d/fixture.obj"
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" "$d/advapi32.lib"
PYTHONPATH=. python3 ws06d/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws06d -Iws03d ws06d/child.c -o "$d/child"
