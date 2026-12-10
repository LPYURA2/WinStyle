#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws05a
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05a/import_stub.c -o build/ws05a/import_stub.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/ws05a/kernel32.dll /implib:build/ws05a/kernel32.lib build/ws05a/import_stub.obj
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05a/fixture.c -o build/ws05a/fixture.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:build/ws05a/fixture.exe build/ws05a/fixture.obj build/ws05a/kernel32.lib
PYTHONPATH=. python3 ws05a/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws05a ws05a/child.c -o build/ws05a/child
