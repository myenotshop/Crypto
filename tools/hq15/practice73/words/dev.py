"""Настройка на открытых фразах 64А и 64Б. Новую серию эта программа не читает."""
import json, re
from pathlib import Path
from reader import read
S = Path(__file__).resolve().parents[2] / 'school64'
for part in 'ab':
    rows = (S / f'{part}.txt').read_text(encoding='utf-8').splitlines()
    k = json.loads((S / f'sveta-{part}.json').read_text())
    k = k['terms'] if isinstance(k, dict) else k
    good = 0
    for i, (r, want) in enumerate(zip(rows, k), 1):
        q = re.search(r'\[(.*)\]', r)[1]
        want = want[0] if isinstance(want, list) else want
        got = read(q)
        good += got[0] == want
        if got[0] != want:
            print(part, i, want, got, q[:150])
    print(part, good, 'из', len(k))
