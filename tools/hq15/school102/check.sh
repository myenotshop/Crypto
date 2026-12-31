#!/bin/sh
set -eu
data=$(cd "$1" && pwd)
cd "$(dirname "$0")"
sha256sum -c source.sha256
old=$(mktemp)
trap 'rm -f "$old"' EXIT
v=0
sh ../school101/check.sh "$data" > "$old" || v=$?
test "$v" -eq 2
test "$(tail -1 "$old")" = "STOP intake"
tail -2 "$old"
python -BO merge.py "$data"
python -BO verify.py
python -BO test.py "$data"
python -BO ../school100/gate.py "$data" check
