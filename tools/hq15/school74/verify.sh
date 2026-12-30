#!/bin/sh
set -eu
python -B audit.py "$1" check
python -B test_gate.py "$1"
python -B recheck.py "$@"
