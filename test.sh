#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
if [[ "$OSTYPE" == msys* ]]; then
    exec python -B tests/check.py
fi
exec python3 -B tests/check.py
