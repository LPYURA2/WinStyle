#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
[ "$(uname -m)" = x86_64 ]
mkdir -p build/ws04c
PYTHONPATH=. python3 ws04c/embed.py
cc -std=gnu11 -O2 -Wall -Wextra -Werror -Ibuild/ws04c -Iws03c ws04c/child.c -o build/ws04c/child
