#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws05b
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05b/import_stub.c -o build/ws05b/import_stub.obj
lld-link /dll /noentry /nodefaultlib /machine:x64 /out:build/ws05b/kernel32.dll /implib:build/ws05b/kernel32.lib build/ws05b/import_stub.obj
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05b/fixture.c -o build/ws05b/fixture.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:build/ws05b/fixture.exe build/ws05b/fixture.obj build/ws05b/kernel32.lib
PYTHONPATH=. python3 ws05b/embed.py
cc -DWS_PROCESS_CONTEXT -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws05b ws05a/child.c -o build/ws05b/child
