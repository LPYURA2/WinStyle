#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws03f
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws03f/import_stub.c -o build/ws03f/import_stub.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/ws03f/kernel32.dll /implib:build/ws03f/kernel32.lib build/ws03f/import_stub.obj
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws03f/fixture.c -o build/ws03f/fixture.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:build/ws03f/fixture.exe build/ws03f/fixture.obj build/ws03f/kernel32.lib
PYTHONPATH=. python3 ws03f/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws03f -Iws03d ws03f/child.c -o build/ws03f/child
