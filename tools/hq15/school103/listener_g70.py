"""Приёмка записи второго слушателя Л1. Слушателю до фиксации НЕ передавать: внутри адреса и журнал.

python3 -B listener_g70.py                 самопроверка на искусственной записи
python3 -B listener_g70.py запись.tsv SHA  проверка; SHA - отпечаток, названный до передачи
Столбцы записи: проход, с_отсчёта, до_отсчёта (исключая), услышано, статус.
Статус: отчётливо | вероятно | неразборчиво | нет речи. Первый проход не исправлять, повтор пишется проходом 2, 3...
Программа находит пробелы и готовит список для ручного решения. Правильность чтения она не определяет.
"""
import hashlib, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATE, END = 16000, 109763243
SILENCE = (1475 * RATE, 16459 * RATE // 10)          # проверенная цифровая тишина после №487
STATUS = ('отчётливо', 'вероятно', 'неразборчиво', 'нет речи')
SERVICE = ('turboscribe', 'транскриб', 'неограниченного')   # вставка сервиса, на дорожке её быть не должно
LONG = 60 * RATE


def words(s):
    return re.findall(r"[\w’']+", s.lower().replace('ʼ', '’').replace("'", '’'))


def has(text, part):
    a, b = words(text), words(part)
    return bool(b) and any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1))


def cues():
    raw = (HERE.parents[2] / 'курс-транскрипции' / '1. Лекція Структура ринку.srt').read_text(encoding='utf-8')
    out = []
    for b in raw.strip().split('\n\n'):
        n, t, text = b.split('\n')
        a, c = ([int(x) for x in re.split('[:,]', p)] for p in t.split(' --> '))
        out.append((int(n), *(((h * 60 + m) * 60 + s) * RATE + ms * 16 for h, m, s, ms in (a, c)), text))
    return out


def journal():
    return [l.split('\t') for l in (HERE.parent / 'speech68' / 'corrections.tsv').read_text(encoding='utf-8').rstrip('\n').split('\n')[1:]]


def parse(raw):
    lines = raw.rstrip('\n').split('\n')
    if lines[0].split('\t') != ['проход', 'с_отсчёта', 'до_отсчёта', 'услышано', 'статус']:
        raise ValueError('столбцы')
    rows = []
    for i, l in enumerate(lines[1:], 2):
        p, a, b, text, st = l.split('\t')
        p, a, b = int(p), int(a), int(b)
        if p < 1 or not 0 <= a < b <= END or st not in STATUS or (st in STATUS[:2] and not words(text)):
            raise ValueError(f'строка {i}')
        rows.append((p, a, b, text, st))
    return rows


def coverage(rows):
    gaps, at = [], 0
    for a, b in sorted((a, b) for p, a, b, *_ in rows if p == 1):
        if a > at:
            gaps.append((at, a))
        at = max(at, b)
    if at < END:
        gaps.append((at, END))
    return gaps


def review(rows):
    first = [r for r in rows if r[0] == 1]
    out = {'пробелы покрытия': coverage(rows)}
    out['длинные окна'] = [r[1:3] for r in first if r[2] - r[1] > LONG and r[4] != 'нет речи']
    out['слова в тишине'] = [r[1:3] for r in rows if SILENCE[0] <= r[1] and r[2] <= SILENCE[1] and r[4] != 'нет речи']
    out['вставка сервиса'] = [r[1:3] for r in rows if any(x in r[3].lower() for x in SERVICE)]
    # речь в титрах есть, а слушатель написал мало слов
    thin, srt = [], cues()
    for p, a, b, text, st in first:
        n = sum(len(words(t)) for k, x, y, t in srt if k > 1 and a <= x and y <= b)
        if n >= 8 and len(words(text)) * 2 < n:
            thin.append((a, b))
    out['мало слов против титров'] = thin
    table = []
    for r in journal():
        x, y = int(r[3]) * 16, int(r[4]) * 16
        text = ' '.join(t for p, a, b, t, st in sorted(first, key=lambda q: q[1]) if a < y and x < b)
        old, new = has(text, r[5]), has(text, r[6])
        if r[1] == 'сверено':
            old, new = False, old           # журнал сам подтвердил титр
        verdict = ('не прослушано' if not text else 'помета, вручную' if r[1] == 'помета' else 'есть оба' if old and new else 'ближе к титру' if old
                   else 'ближе к журналу' if new else 'смотреть вручную')
        table.append((r[0], r[2], r[7], verdict))
    return out, table


def show(rows):
    out, table = review(rows)
    for k, v in out.items():
        print(f'{k}: {len(v)}', *(f'{a / RATE:.3f}-{b / RATE:.3f} с' for a, b in v[:10]), sep='  ')
    for v in sorted({t[3] for t in table}):
        print(v, sum(t[3] == v for t in table), ' '.join(t[0] for t in table if t[3] == v))
    sure = [t for t in table if t[2] == 'отчётливо']
    print(f"в {len(sure)} отчётливых записях повторён титр: {sum(t[3] == 'ближе к титру' for t in sure)}")
    return any(out.values())


def selftest():
    srt = cues()
    j = {}
    for r in journal():
        if r[1] == 'замена':
            j.setdefault(int(r[2]), []).append(r)
    rows, at = [], 0
    for n, a, b, text in srt:
        for r in j.get(n, []):
            text = text.replace(r[5], '' if r[6] == '[удалить]' else r[6], 1)
        if n == 1:
            text = text.split(') ')[-1]
        if a > at:
            rows.append((1, at, a, '', 'нет речи'))
        rows.append((1, a, b, text, 'отчётливо'))
        at = b
    rows.append((1, at, END, '', 'нет речи'))
    out, table = review(rows)
    assert not any(out.values()), {k: v[:3] for k, v in out.items()}
    assert len(table) == len(journal()) and sum(t[3] == 'ближе к журналу' for t in table) >= 60
    raw = 'проход\tс_отсчёта\tдо_отсчёта\tуслышано\tстатус\n' + '\n'.join('\t'.join(map(str, r)) for r in rows) + '\n'
    assert parse(raw) == rows
    k = 0
    def caught(rows2, name):
        assert review(rows2)[0][name], name
    caught(rows[:500] + rows[501:], 'пробелы покрытия'); k += 1
    caught(rows[:-1], 'пробелы покрытия'); k += 1
    caught(rows[:500] + [(2, *rows[500][1:])] + rows[501:], 'пробелы покрытия'); k += 1   # повтор вместо первого прохода
    caught(rows + [(1, 1500 * RATE, 1501 * RATE, 'дякую за перегляд', 'вероятно')], 'слова в тишине'); k += 1
    caught([(1, 0, srt[0][2], srt[0][3], 'отчётливо')] + rows, 'вставка сервиса'); k += 1
    caught([(1, 0, END, 'лекція про ринок', 'отчётливо')], 'длинные окна'); k += 1
    caught([(1, 0, END, 'лекція про ринок', 'отчётливо')], 'мало слов против титров'); k += 1
    copy = [(1, a, b, t, 'отчётливо') for n, a, b, t in srt]
    same = [t for t in review(copy)[1] if t[2] == 'отчётливо' and t[3] == 'ближе к титру']
    assert len(same) >= 45, len(same); k += 1                                              # переписанный SRT виден
    for bad in ('\t0\t', '\tслышно\n'):
        try:
            parse(raw.replace('\t0\t', '\t-1\t', 1) if bad == '\t0\t' else raw.replace('\tотчётливо\n', bad, 1))
        except ValueError:
            k += 1
    assert k == 10
    print(f'самопроверка OK, подмен найдено {k}; переписанный SRT даёт {len(same)} повторов титра в отчётливых записях')


if __name__ == '__main__':
    if len(sys.argv) == 1:
        selftest()
    else:
        data = Path(sys.argv[1]).read_bytes()
        if hashlib.sha256(data).hexdigest() != sys.argv[2]:
            sys.exit('отпечаток записи другой')
        sys.exit(2 if show(parse(data.decode('utf-8'))) else 0)
