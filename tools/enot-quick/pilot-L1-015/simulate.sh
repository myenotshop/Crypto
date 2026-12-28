#!/bin/sh
set -eu
export PYTHONPATH=work
mkdir sim
cp first.srt sim/first.srt
ffmpeg -loglevel error -f lavfi -i 'color=s=160x90:r=60:d=6860.233,drawbox=x=12:y=30:w=90:h=1:color=white:t=fill:enable=between(t\,4005.82\,4006.2)' -an -c:v libx264 -threads 3 -preset ultrafast -frames:v 411614 sim/first.mp4
ENOT_FIRST_TEST=1 python3 - <<'PY'
import engine
from pathlib import Path
root=Path('sim').resolve()
engine.prepare(root/'first.mp4',root,root)
PY
python3 fulltest.py first.srt
