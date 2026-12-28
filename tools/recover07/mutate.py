"""Намеренные поломки: каждую обязан поймать хотя бы один тест. python3 -B mutate.py ЗАКРЕПЛЁННОЕ"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE, PINS = Path(__file__).parent, str(Path(sys.argv[1]).resolve())
BREAKS = [
    ('recover07.py', 'return k + 1\n', 'return k\n'),
    ('recover07.py', 'if received < at:', 'if received <= at:'),
    ('recover07.py', 'if position <= self._start:', 'if position < self._start:'),
    ('recover07.py', "good[i // SIZE] += y == self._guess", "good[i // SIZE] += 1"),
    ('recover07.py', 'g >= self._need', 'g > self._need'),
    ('recover07.py', 'if g >= self._need), None)', 'if g >= self._need or sum(good) >= self._need), None)'),
    ('recover07.py', 'if received < self._times[i][1]:', 'if False:'),
    ('recover07.py', 'if self._known[i][1] != y:', 'if False:'),
    ('recover07.py', '+ GRACE <= at', '<= at'),
    ('recover07.py', '< ASKS:', '<= ASKS:'),
    ('recover07.py', 'and not dead[w] and', 'and'),
    ('recover07.py', 'times = tuple((at, due) for at, due in times)', 'times = tuple(times)'),
    ('recover07.py', '@dataclass(frozen=True)', '@dataclass'),
    ('recover07.py', 'return old  ', 'pass  '),
    ('recover07.py', "if last.state != 'opened':", 'if False:'),
    ('recover07.py', 'or step == TICKS - 1 else', 'else'),
    ('recover07.py', 'if type(t) is not int or t < self._clock:', 'if False:'),
    ('recover07.py', "if times[0][0] <= s['at'] or", 'if'),
    ('recover07.py', 'if audit and (', 'if False and ('),
    ('lab07r.py', "(4 * sum(hits) - 3 * len(said)", "(4 * sum(hits) - 2 * len(said)"),
]


def check(item):
    name, old, new = item
    with tempfile.TemporaryDirectory() as d:
        for f in HERE.glob('*.py'):
            shutil.copy(f, d)
        text = (Path(d) / name).read_text()
        assert text.count(old) == 1, (name, old, text.count(old))
        (Path(d) / name).write_text(text.replace(old, new))
        return subprocess.run([sys.executable, '-B', 'test_recover07.py', PINS], cwd=d, capture_output=True).returncode != 0


with ThreadPoolExecutor(4) as pool:
    caught = list(pool.map(check, BREAKS))
for ok, (_, old, _) in zip(caught, BREAKS):
    print('поймана' if ok else 'ПРОПУЩЕНА', '|', old.strip()[:60])
print(sum(caught), 'из', len(BREAKS))
sys.exit(not all(caught))
