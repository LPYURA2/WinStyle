#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws04b
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws04b/import_stub.c -o build/ws04b/import_stub.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/ws04b/kernel32.dll /implib:build/ws04b/kernel32.lib build/ws04b/import_stub.obj
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws04b/fixture.c -o build/ws04b/fixture.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:build/ws04b/fixture.exe build/ws04b/fixture.obj build/ws04b/kernel32.lib
PYTHONPATH=. python3 ws04b/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws04b ws04b/child.c -o build/ws04b/child
