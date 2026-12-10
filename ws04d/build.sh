#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws04d
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws04d/import_stub.c -o build/ws04d/import_stub.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/ws04d/kernel32.dll /implib:build/ws04d/kernel32.lib build/ws04d/import_stub.obj
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws04d/fixture.c -o build/ws04d/fixture.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:build/ws04d/fixture.exe build/ws04d/fixture.obj build/ws04d/kernel32.lib
PYTHONPATH=. python3 ws04d/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws04d ws04d/child.c -o build/ws04d/child
