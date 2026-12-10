#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/ws05c
d=build/ws05c
clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05c/leaf.c -o "$d/leaf.obj"
lld-link /dll /entry:attach /nodefaultlib /machine:x64 /base:0x180400000 /out:"$d/leaf.dll" /implib:"$d/leaf.lib" "$d/leaf.obj"
for mode in normal fail; do
    mkdir -p "$d/$mode"
    flags=
    [ "$mode" != fail ] || flags=-DFAIL_ATTACH
    clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector $flags -c ws05c/top.c -o "$d/$mode/top.obj"
    lld-link /dll /entry:attach /nodefaultlib /machine:x64 /base:0x180500000 /out:"$d/$mode/top.dll" /implib:"$d/$mode/top.lib" "$d/$mode/top.obj" "$d/leaf.lib"
    clang --target=x86_64-pc-windows-msvc -O2 -ffreestanding -fno-stack-protector -c ws05c/root.c -o "$d/$mode/root.obj"
    lld-link /entry:entry /subsystem:console /nodefaultlib /machine:x64 /out:"$d/$mode/root.exe" "$d/$mode/root.obj" "$d/$mode/top.lib"
done
PYTHONPATH=. python3 ws05c/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws05c -Iws03c ws05c/child.c -o "$d/child"
