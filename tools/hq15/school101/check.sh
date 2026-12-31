#!/bin/sh
set -eu
root=$(cd "$1" && pwd)
cd "$(dirname "$0")"
sh ../school100/checks.sh "$root" && exit 1 || test "$?" -eq 2
python -B link.py "$root"
python -B verify.py
python -B targets.py
python -B negative.py "$root"
python -B coverage.py
python -B tail.py
python -B ../school100/gate.py "$root" check
