"""Открытая диагностика OP8w8W5cYcs. Локально, Python 3.10+, без медиа и сети."""
import hashlib
import sys
from collections import Counter
from pathlib import Path

EXPECTED = '7b9b35b459d5b685580843b14593851e4f640e65857a81a0a9074d34b6e8ea09'

def check(ok):
    if not ok:
        raise ValueError('Несоответствие входа или результата контроля')

def parse(data):
    rows = []
    for i, line in enumerate(data.decode('utf-8').splitlines(), 1):
        num, mark, words = line.split('\t', 2)
        parts = list(map(int, mark.split(':')))
        check(len(parts) in (2, 3) and all(0 <= x < 60 for x in parts[-2:]))
        t = sum(x * 60**k for k, x in enumerate(reversed(parts)))
        check(int(num) == i and (not rows or rows[-1][1] <= t))
        rows.append((i, t, words))
    check(hashlib.sha256(data).hexdigest() == EXPECTED)
    return rows

def gaps(spans, end):
    cursor = 0
    missing = []
    for a, b in sorted(spans):
        check(0 <= a < b <= end)
        if cursor < a:
            missing.append((cursor, a))
        cursor = max(b, cursor)
    if cursor < end:
        missing.append((cursor, end))
    return missing

def run(data):
    rows = parse(data)
    starts = [t for _, t, _ in rows]
    diffs = [b-a for a, b in zip(starts, starts[1:])]
    hits = Counter(w for _, _, w in rows)
    print('Строк, стартов, совпадений, шагов >=12 с, максимум с, крайние старты с',
          len(rows), len(set(starts)), diffs.count(0), sum(x >= 12 for x in diffs),
          max(diffs), starts[0], starts[-1])
    print('Различных текстов, групп совпадений, строк в них',
          len(hits),sum(n>1 for n in hits.values()),sum(n for n in hits.values() if n>1))
    parts = [rows[i:i+100] for i in range(0, 1000, 100)] + [rows[1000:]]
    check([r for part in parts for r in part] == rows and len(rows) == 1104)
    # Номер строки обязателен, группировка по времени или словам уничтожила бы материал.
    for identity in (1, 2):
        check(len({r[identity]: r for r in rows}) < len(rows))
    lines = data.splitlines(keepends=True)
    for changed in (lines[:11]+lines[12:],lines[:11]+lines[11:12]+lines[11:],
                    lines[:11]+lines[11:13][::-1]+lines[13:],lines[:-1],
                    lines[:16]+[lines[16].replace(b'[',b'(')]+lines[17:]):
        try:
            parse(b''.join(changed))
        except ValueError:
            continue
        raise AssertionError('не замечена подмена')
    check(gaps([(0,6),(5,9)],10) == [(9,10)])
    check(gaps([(6,10),(0,4)],10) == [(4,6)])
    check(gaps([(0,8),(4,5),(8,10)],10) == [])
    check(gaps([],10) == [(0,10)])
    print('11 частей собраны без потерь. 5 подмен отклонены. 4 проверки дыр пройдены.')
    print('Аудио, кадры, понимание и пригодность не измерены.')

if __name__=='__main__':
    run(Path(sys.argv[1]).read_bytes())
