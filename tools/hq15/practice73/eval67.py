"""Оценка сохранённых ответов раздела 67. Ученик не запускается, его код не используется.

python3 -B eval67.py ПАПКА    в папке свечи Binance USD-M с data.binance.vision, файлы СИМВОЛ-период.zip
Восемь условий: ключ восстановлен по отпечатку, закреплённому обеими сторонами до ответов.
216 срезов: отдельных ключей не было, эталон считается здесь по раздельным файлам 1m, 3m, 5m, 15m и 1h.
"""
import hashlib, json, sys, zipfile
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'school67'
lines = lambda n: [json.loads(l) for l in (SRC / n).read_text(encoding='utf-8').split('\n') if l]
sign = lambda a, b: (b > a) - (b < a)


def eight():
    key = []
    for minute, start, last, before in json.loads((SRC / 'cases.json').read_text()):
        number = -(-minute // 15)                      # номер текущего интервала, граница принадлежит закрывшемуся
        age, now = minute - 15 * (number - 1), sign(start, last)
        key.append([now if age == 15 else before, now, age, age == 15])
    raw = json.dumps(key, separators=(',', ':')) + '\n'
    digest = hashlib.sha256(raw.encode()).hexdigest()
    for side in 'ls':
        assert (SRC / f'key-{side}.sha256').read_text().strip() == digest, 'ключ не тот'
    first = lines('first.jsonl')
    return sum(a == b for a, b in zip(key, first)), len(key), len(first)


def bars(folder, symbol, tf):
    with zipfile.ZipFile(folder / f'{symbol}-{tf}.zip') as z:
        rows = z.read(z.namelist()[0]).decode().split('\n')[1:]
    return {int(r[0]) // 1000: r[1:5] for r in (l.split(',') for l in rows if l)}


def slices(folder):
    answers = lines('market-first.jsonl')
    good, wrong, same, at = 0, [], [], 0
    flips = {15: [0, 0, 0], 60: [0, 0, 0]}
    for g in json.loads((SRC / 'market.json').read_text()):
        name = g['id'].replace('1m.json', '') + 'USDT'
        data = {w: bars(folder, name, t) for w, t in ((1, '1m'), (3, '3m'), (5, '5m'), (15, '15m'), (60, '1h'))}
        begin = {'AVAXUSDT': 1797746400, 'TRXUSDT': 1797832800, 'BCHUSDT': 1798524000}[name]
        one = [[t, *data[1][t]] for t in range(begin, begin + 21600, 60)]
        forms = (one, [[r[0], *(str(Decimal(x).normalize()) for x in r[1:])] for r in one], [[r[0], *map(float, r[1:])] for r in one])
        same.append(any(hashlib.sha256(json.dumps(f, separators=(',', ':')).encode()).hexdigest() == g['digest'] for f in forms))
        body = lambda w, t: sign(Decimal(data[w][t][0]), Decimal(data[w][t][3]))
        for cut in range(5, 361, 5):
            end = begin + cut * 60
            seen = {}
            for w in (1, 3, 5):
                t = end - w * 60 - (end % (w * 60))
                seen[str(w)] = body(w, t) if t >= begin else None
            for w in (15, 60):
                size = w * 60
                left = end - 1 - (end - 1) % size          # окно, которому принадлежит последняя закрытая минута
                now = sign(Decimal(data[w][left][0]), Decimal(data[1][end - 60][3]))
                done = end == left + size
                before = body(w, left) if done else body(w, left - size) if left - size >= begin else None
                seen[str(w)] = [before, now, (end - left) // 60, done]
                if not done:
                    final = body(w, left)
                    flips[w][0] += 1
                    flips[w][1] += now != final
                    flips[w][2] += now * final == -1
            want = dict(at=end, observed=seen, trend=None, correction=None, reason='price_change_only')
            if answers[at] == want:
                good += 1
            else:
                wrong.append((name, cut, want, answers[at]))
            at += 1
    return good, at, len(answers), wrong, same, flips


if __name__ == '__main__':
    print('восемь условий: совпало %d из %d, ответов %d' % eight())
    good, n, total, wrong, same, flips = slices(Path(sys.argv[1]))
    print(f'срезы: совпало {good} из {n}, ответов {total}, байты входа восстановлены {same}')
    for w, (a, b, c) in flips.items():
        print(f'M{w}: незавершённых срезов {a}, после закрытия знак другой {b}, строгая смена плюса и минуса {c}')
    for x in wrong[:5]:
        print(x)
