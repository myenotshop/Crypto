"""Намеренные поломки: ловят ли их тесты.  python3 -B mutate.py ЗАКРЕПЛЁННОЕ"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE, PINS = Path(__file__).parent, str(Path(sys.argv[1]).resolve())
CASES = [
    ('audit07.py', '1 / self.pi, at', '2 / self.pi, at'),
    ('audit07.py', 'len(self.asked) >= self.B', 'len(self.asked) > self.B'),
    ('audit07.py', 'self.fate[i] = 1  ', 'self.fate[i] = 0  '),
    ('audit07.py', '                self.fate[i] = 0', '                self.fate[i] = 1'),
    ('audit07.py', '[1] + GRACE <= at', '[1] <= at'),
    ('audit07.py', 'draw(self.secret, i) < self.pi', 'draw(self.secret, 0) < self.pi'),
    ('audit07.py', 'draw(self.secret, i) < self.pi', '(i not in self.known or not self.known[i][1])'),
    ('audit07.py', 'self.known[i][0] < at', 'self.known[i][0] <= at'),
    ('audit07.py', 'if t[1] < at', 'if t[1] <= at'),
    ('audit07.py', 'if self._visible(i, at):', 'if i in self.known and False:'),
    ('audit07.py', '(f + w) / 2 for', 'max(f, w) for'),
    ('audit07.py', 'x >= LIMIT', 'x >= LIMIT / 2'),
    ('audit07.py', "'suspect' if c['why'] == 'weakened' else c['why']", "'confident' if c['why'] == 'weakened' else c['why']"),
    ('audit07.py', '0 if y is None or y else', '0 if y else'),
    ('audit07.py', 'received <= self.asked[i]', 'False'),
    ('audit07.py', 'i not in self.asked or', 'i in self.asked and'),
    ('audit07.py', 'self.known[i][1] != y', 'False'),
    ('audit07.py', 'self.known.setdefault(i, (received, y))', 'self.known[i] = (received, y)'),
    ('audit07.py', '        if audit:\n', '        if i in self.asked:\n'),
    ('audit07.py', "hashlib.sha256(secret.encode()).hexdigest()]", "'']"),
    ('audit07.py', '(z - m)), (b', '(z - 2 * m)), (b'),
    ('lab07a.py', '(.05 if y else .80)', '(.80 if y else .05)'),
    ('lab07a.py', "- PRICE *", "+ PRICE *"),
    ('lab07a.py', "if not r[a]['false'] and not r[b]['false']", "if True"),
    ('lab07a.py', '[None] * N, [x if x and x[1]', '[None] * N, [x if x'),
]


def caught(case):
    name, old, new = case
    with tempfile.TemporaryDirectory() as d:
        for f in HERE.glob('*.py'):
            shutil.copy(f, d)
        p = Path(d) / name
        text = p.read_text()
        assert text.count(old) == 1, (old, text.count(old))
        p.write_text(text.replace(old, new))
        return subprocess.run([sys.executable, '-B', 'test_audit07.py', PINS], cwd=d, capture_output=True).returncode != 0


assert not caught(('audit07.py', 'GRACE, FULL', 'GRACE, FULL')), 'unbroken code must pass'
with ThreadPoolExecutor(4) as pool:
    found = list(pool.map(caught, CASES))
print(f'{sum(found)}/{len(CASES)}', [c[:3] for c, ok in zip(CASES, found) if not ok])
