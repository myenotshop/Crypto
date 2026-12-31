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
    ('хвост', 'if want != stop:', 'if False:'),
    ('простой', 'if quiet >= IDLE:', 'if False:'),
    ('граница простоя', 'if quiet >= IDLE:', 'if quiet > IDLE:'),
    ('сброс простоя', 'quiet = 0 if r[5] else quiet + size', 'quiet = quiet + size * (not r[5])'),
    ('начало простоя', "raise Refused('no_trades', r[0] + size - quiet)", "raise Refused('no_trades', r[0])"),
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
    ('ставки: интервал', 'hours not in (1, 2, 4, 8) or ', ''),
    ('ставки: точность времени', 'abs(t - at) > 1000 or ', ''),
    ('ставки: сетка', ' or at % (hours * HOUR):', ':'),
    ('ставки: вне окна', 'if not start <= at < end:', 'if False:'),
    ('ставки: величина', 'if not abs(rate) < 1:', 'if False:'),
    ('ставки: начало', 'if at != first:', 'if False:'),
    ('ставки: листинг', '(listed // (hours * HOUR) + 1)', '(listed // (hours * HOUR))'),
    ('ставки: порядок', 'elif at < slot:', 'elif False:'),
    ('ставки: разные копии', 'if list(item) != list(last):', 'if False:'),
    ('ставки: пропуск', 'if at not in (slot + last[1] * HOUR, (slot // step + 1) * step):', 'if False:'),
    ('ставки: только прежний шаг', '(slot + last[1] * HOUR, (slot // step + 1) * step)', '(slot + last[1] * HOUR,)'),
    ('ставки: только новый шаг', '(slot + last[1] * HOUR, (slot // step + 1) * step)', '((slot // step + 1) * step,)'),
    ('ставки: новая сетка', '(slot // step + 1) * step)', 'slot + step)'),
    ('конец: до начала', 'if stop <= first:', 'if False:'),
    ('конец: округление', '-(-ended // size) * size', 'ended // size * size'),
    ('конец: сделка после', 'if turnover:', 'if False:'),
    ('конец: пустая последняя свеча', 'and not rows[-1][5]:', 'and False:'),
    ('конец: за окном', 'ended <= end and', 'True and'),
    ('ставки: ещё рано', '* 8 * HOUR >= end:', '* 8 * HOUR >= 0:'),
    ('ставки: рано на границе', '* 8 * HOUR >= end:', '* 8 * HOUR > end:'),
    ('архив не читается', 'except (zipfile.BadZipFile, UnicodeDecodeError):', 'except UnicodeDecodeError:'),
    ('конец: сутки', 'if tail - ended < IDLE:', 'if False:'),
    ('конец: граница суток', 'if tail - ended < IDLE:', 'if tail - ended <= IDLE:'),
    ('конец: дыра в минутах', 'if b[0] - a[0] not in (0, MINUTE):', 'if False:'),
    ('конец: другие отказы', "if e.code not in ('no_trades', 'missing'):", "if e.code != 'no_trades':"),
    ('ставки: пометка смены', 'if gap > min(last[1], hours):', 'if False:'),
    ('ставки: конец', 'if end - slot > last[1] * HOUR:', 'if False:'),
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
