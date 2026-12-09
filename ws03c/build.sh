#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws03c
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws03c/fixture.c -o build/ws03c/fixture.obj
lld-link /entry:entry /subsystem:console /nodefaultlib /fixed /machine:x64 /out:build/ws03c/fixture.exe build/ws03c/fixture.obj build/ws03b/kernel32.lib
PYTHONPATH=. python3 ws03c/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws03c ws03c/child.c -o build/ws03c/child
