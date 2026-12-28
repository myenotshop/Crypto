"""Намеренные поломки: ловят ли их тесты.  python3 -B mutate.py ЗАКРЕПЛЁННОЕ"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE, PINS = Path(__file__).parent, str(Path(sys.argv[1]).resolve())
CASES = [
    ('slow07.py', '(a + 1 / size) * (', 'max(a, 1 / size) * ('),
    ('slow07.py', ' + 1 - n / size', ''),
    ('slow07.py', 'best = tuple(HIT if y', 'best = tuple(MISS if y'),
    ('slow07.py', 'highs = path(p0, tuple(MISS', 'highs = path(p0, tuple(HIT'),
    ('slow07.py', 'next(i for i, x in zip(place, lows) if x >= H)', '[i for i, x in zip(place, lows) if x >= H][-1]'),
    ('slow07.py', 'max(highs) >= H', 'False'),
    ('slow07.py', 'known < FEW', 'known <= FEW'),
    ('slow07.py', 'gaps > GAPS', 'gaps >= GAPS'),
    ('slow07.py', 'seen[-LAST:]', 'seen'),
    ('slow07.py', "'suspect' if low >= Hw else", "'suspect' if low >= H else"),
    ('slow07.py', 'None if r[0] >= at', 'None if r == late or r[0] > at'),
    ('slow07.py', 'bisect_left(self.dues, at)', 'bisect_left(self.dues, at + 1)'),
    ('slow07.py', 'int(r[1] == good)', 'r[1]'),
    ('slow07.py', "if received < self.claim['times'][i][1]", 'if received < 0'),
    ('slow07.py', 't < self.clock', 'False'),
    ('slow07.py', 'if self.known[i] != (received, y)', 'if False'),
    ('lab07s.py', 'if t >= start), None)', 'if t >= 0), None)'),
    ('lab07s.py', 'any(t < start', 'any(t < 0'),
    ('lab07s.py', 'loss[0 if y else 1]', 'loss[1 if y else 0]'),
    ('lab07s.py', "3 - 4 * ps[i] for", "4 * ps[i] - 3 for"),
    ('lab07s.py', "if r['found'] is None]", "if r['found'] is None and not r['silent_end']]"),
]


def caught(case):
    name, old, new = case
    with tempfile.TemporaryDirectory() as d:
        for f in HERE.glob('*'):
            if f.is_file():
                shutil.copy(f, d)
        p = Path(d) / name
        text = p.read_text()
        assert text.count(old) == 1, (old, text.count(old))
        p.write_text(text.replace(old, new))
        return subprocess.run([sys.executable, '-B', 'test_slow07.py', PINS], cwd=d, capture_output=True).returncode != 0


assert not caught(('slow07.py', 'FEW, LAST', 'FEW, LAST')), 'unbroken code must pass'
with ThreadPoolExecutor(4) as pool:
    found = list(pool.map(caught, CASES))
print(f'{sum(found)}/{len(CASES)}', [c[:2] for c, ok in zip(CASES, found) if not ok])
