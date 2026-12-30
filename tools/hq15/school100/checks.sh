#!/bin/sh
set -eu
data=$(cd "$1" && pwd)
cd "$(dirname "$0")"
python -B separate.py "$data"
python -B test.py "$data"
python -B rebuild_test.py "$data"
python -B ../school84/verify.py "$data" check
python -B ../school99/final.py check
python -B ../school74/checklist.py "$data" check && exit 1 || test "$?" -eq 2
python -B check_gate.py "$data"
python -B gate.py "$data" check
