#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
if [[ "$OSTYPE" == msys* ]]; then
    exec python -B src/main.py "$@"
fi
exec python3 -B src/main.py "$@"
