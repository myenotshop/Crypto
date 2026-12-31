#!/bin/sh
set -eu
cd "$(dirname "$0")"
python -B ../school84/verify.py "$1" check
python -B verify.py check
python -B ../school74/checklist.py "$1" check
