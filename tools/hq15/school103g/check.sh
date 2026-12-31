#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c source.sha256
for f in compose verify examples bridges delta controls
do
    python -BO "$f.py"
done
