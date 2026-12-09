#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws03d
# Reuse the exact owned WS-03C fixture, including its denied direct getpid probe.
cp build/ws03c/fixture.h build/ws03d/fixture.h
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws03d ws03d/child.c -o build/ws03d/child
