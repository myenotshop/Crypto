"""python3 mutants.py — отключить каждую проверку в копии candles.py: тесты обязаны упасть."""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CHANGES = [
    ('граница окна', 'if start % size or end % size or start >= end:', 'if False:'),
    ('окно ещё не закрыто', 'if end > now:', 'if False:'),
    ('граница закрытия окна', 'if end > now:', 'if end >= now:'),
    ('листинг позже окна', 'if first >= end:', 'if False:'),
    ('округление листинга', '-(-listed // size) * size', 'listed // size * size'),
    ('сетка времени', 'if type(t) is not int or t % size:', 'if False:'),
    ('целое время', 'type(t) is not int or ', ''),
    ('вне окна', 'if not start <= t < end:', 'if False:'),
    ('порядок', 'if last is not None and t < last[0]:', 'if False:'),
    ('разные копии', 'if list(bar) != list(last):', 'if False:'),
    ('закрытие свечи', 'if close != t + size - 1:', 'if False:'),
    ('числа', 'all(math.isfinite(x) for x in bar[1:6]) and ', ''),
    ('положительная цена', '0 < l <= min', 'l <= min'),
    ('минимум', 'l <= min(o, c)', 'l <= max(o, c)'),
    ('максимум', 'max(o, c) <= h', 'min(o, c) <= h'),
    ('оборот', ' and turnover >= 0', ''),
    ('свеча до листинга', 'if t + size <= listed:', 'if False:'),
    ('неполная свеча листинга', 'partial += 1                          # минуты до листинга в этой свече не существовали\n            continue',
     'partial += 1\n            first = t'),
    ('дыра и начало', 'if t != want:', 'if False:'),
    ('хвост', 'if want != end:', 'if False:'),
    ('доступность на границе', '<= now]', '< now]'),
    ('доступность раньше', 'r[0] + SIZE[frame] <= now]', 'r[0] <= now]'),
    ('дыра в минутах', 'if b[0] - a[0] != step:', 'if False:'),
    ('кратность', 'if size % step or size <= step:', 'if False:'),
    ('неполный край', 'len(rows) - count + 1, count', 'len(rows), count'),
    ('начало набора', 'if r[0] % size == 0)', 'if True)'),
    ('закрытый период', 'if last >= CLOSED_FROM or first > last:', 'if first > last:'),
    ('сумма архива', " or hashlib.sha256(data).hexdigest() != note[0].lower()", ''),
    ('имя в сумме', " or note[1].lstrip('*') != name + '.zip'", ''),
    ('файл в архиве', "if z.namelist() != [name + '.csv']:", 'if False:'),
    ('месяц листинга', 'if month < first:', 'if True:'),
    ('запись при отказе', 'if bad:', 'if False:'),
    ('старая папка', 'if os.path.exists(folder):', 'if False:'),
]


def survives(change):
    name, old, new = change
    with tempfile.TemporaryDirectory() as d:
        shutil.copy(os.path.join(HERE, 'test_candles.py'), d)
        with open(os.path.join(HERE, 'candles.py'), encoding='utf8') as f:
            text = f.read()
        with open(os.path.join(d, 'candles.py'), 'w', encoding='utf8') as f:
            f.write(text.replace(old, new))
        r = subprocess.run([sys.executable, '-m', 'unittest', '-f', 'test_candles'], cwd=d, capture_output=True, text=True)
    return r.returncode == 0 or 'Ran ' not in r.stderr or 'SyntaxError' in r.stderr


def main():
    with open(os.path.join(HERE, 'candles.py'), encoding='utf8') as f:
        text = f.read()
    for name, old, _ in CHANGES:
        if text.count(old) != 1:
            raise SystemExit(f'Место не найдено однозначно: {name}')
    if survives(('без правки', '\0', '')) is False:
        raise SystemExit('Тесты падают и без порчи.')
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        alive = list(pool.map(survives, CHANGES))
    for (name, *_), bad in zip(CHANGES, alive):
        print('ПРОПУЩЕНО' if bad else 'поймано', name)
    print(f'Поймано {len(CHANGES) - sum(alive)} из {len(CHANGES)}')
    sys.exit(any(alive))


if __name__ == '__main__':
    main()
