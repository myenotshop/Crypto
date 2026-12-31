#!/bin/sh
set -eu
data=$(cd "$1" && pwd)
cd "$(dirname "$0")"
sha256sum -c source.sha256
log=$(mktemp)
trap 'rm -f "$log"' EXIT
v=0
sh ../school102/check.sh "$data" > "$log" || v=$?
test "$v" -eq 2
test "$(tail -1 "$log")" = 'STOP intake'
tail -2 "$log"
python -BO compose.py
python -BO verify.py
python -BO examples.py
python -BO bridges.py
python -BO controls.py
python -BO ../school100/gate.py "$data" check
