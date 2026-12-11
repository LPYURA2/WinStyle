#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws09a
d=build/ws09a
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws09a/fixture.c -o "$d/fixture.obj"
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" build/ws06b/kernel32.lib build/ws06d/advapi32.lib build/ws08a/winmm.lib
PYTHONPATH=. python3 ws09a/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws09a -Iws03d ws09a/child.c -o "$d/child"
