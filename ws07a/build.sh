#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws07a
d=build/ws07a
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws07a/fixture.c -o "$d/fixture.obj"
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:"$d/fixture.exe" "$d/fixture.obj" build/ws06b/kernel32.lib build/ws06d/advapi32.lib
PYTHONPATH=. python3 ws07a/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws07a -Iws03d ws07a/child.c -o "$d/child"
