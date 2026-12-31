"""Живые предложения лектора из титров Л1, отбор хешем. Печатает фразы без ответов ученика."""
import hashlib, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1] / 'school103'))
from listener_g70 import cues
out, buf, a = [], '', None
for n, x, y, t in cues():
    a = a or n
    buf = (buf + ' ' + t).strip()
    if re.search(r'[.?!]$', t):
        out.append((a, n, buf))
        buf, a = '', None
want = [s for s in out if re.search(r'максимум|мінімум|злам|конфірм|confirm|структурн\w+ точк|тренд|hover|lower|хавер|ловер', s[2].lower()) and 5 <= len(s[2].split()) <= 28 and s[0] > 260]
want.sort(key=lambda s: hashlib.sha256(f'живое/{s[0]}'.encode()).hexdigest())
print(len(out), len(want), file=sys.stderr)
start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
for a, b, t in want[start:start + 30]:
    print(f'{a}-{b}\t{t}')
