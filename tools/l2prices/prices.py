"""Свечи для урока 2. Условия в CONDITIONS.md, итог в README.md. Нужна сеть.

python3 prices.py split                          кто в какую часть попал, пишет split.csv (цены не читает)
python3 prices.py verify                         проверить всё, записать result.csv; цены на диск не пишутся, печатаются только счётчики
python3 prices.py fetch учёба ПАПКА              скачать часть, сверить с result.csv
python3 prices.py fetch экзамен ПАПКА "кто и зачем открыл"     то же для экзамена и запаса, строка добавится в opened.txt

Файлы в папке называются как в архиве, МОНЕТА-15m-ГОД-МЕСЯЦ.zip и МОНЕТА-1h-…, у каждого первая строка — заголовок.
"""
import concurrent.futures as futures
import csv
import datetime as dt
import hashlib
import io
import os
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'data01'), str(HERE.parent / 'eval01')]
import candles as C
import payments_scan
import seen

# Часть: доля монет по sha256, первый и последний месяц. Границы долей идут подряд.
PARTS = {'учёба': (.25, '2022-09', '2023-05'), 'экзамен': (.45, '2023-07', '2024-04'), 'запас': (.30, '2024-06', '2024-11')}
NOT_COINS = {'BTCDOMUSDT', 'DEFIUSDT', 'FOOTBALLUSDT', 'BLUEBIRDUSDT', 'USDCUSDT'}
FULL_MONTHS, STILL, GAP = 3, .05, dt.timedelta(days=30)
HEADER = 'open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore'


kept, download = {}, C.read


def read(url):
    """Каждый архив M15 и H1 нужен дважды: для проверки и чтобы сохранить. Второй раз берём из памяти."""
    if '/klines/' not in url or not re.search(r'-(15m|1h)-\d{4}-\d\d\.zip$', url):
        return download(url)
    if url in kept:
        return kept.pop(url)
    kept[url] = download(url)
    return kept[url]


C.read = read
# Разметке ставки финансирования не нужны. Для сделок проверять отдельно, history.py в копии Енота.
C.rates, C.payments = (lambda *_: []), (lambda *_: ([], None))


def root(symbol):
    """Имя, от которого считается часть. Правило закреплено в день деления: новые переименования в seen.py монету между частями не двигают."""
    s = re.sub(r'^(1000000|10000|1000|1M)(?=[A-Z])', '', symbol[:-4])
    return {'MATIC': 'POL', 'RNDR': 'RENDER', 'LUNA': 'LUNC'}.get(s, s)


def part(symbol):
    """Часть по имени. Множитель и старое имя не в счёт: 1000SHIB и SHIB, MATIC и POL — одна монета."""
    share = int(hashlib.sha256(root(symbol).encode()).hexdigest()[:12], 16) / 16 ** 12
    for name, (width, *_) in PARTS.items():
        if share < width:
            return name
        share -= width
    return name


def window(name):
    _, first, last = PARTS[name]
    return [dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc) for t in (C.edge(first)[0], C.edge(last)[1])]


def touched(rows, symbol, name):
    """Записи реестра о ценах и исходах этой монеты ближе 30 дней к её части, отдельно — записи о качестве."""
    a, b = window(name)
    c, asof = seen.coin(symbol), seen.when(seen.ASOF)
    hard, soft = [], []
    for r in rows:
        if r['level'] == 'неизвестно' or not seen.has(r, c):
            continue
        x, y = r['a'], r['b'] or asof
        if r['level'] == 'качество':
            if (x is None or x < b) and a < y:
                soft.append(r['id'])
        elif (x is None or x < b + GAP) and a - GAP < y:
            hard.append(r['id'])
    return hard, soft


def months_inside(there, name):
    _, first, last = PARTS[name]
    return [m for m in there if first <= m <= last]


def split():
    rows, out = seen.load(), []
    with futures.ThreadPoolExecutor(24) as pool:
        names = sorted(payments_scan.symbols())
        for s, there in zip(names, pool.map(lambda s: C.months(s, '15m'), names)):
            name = part(s)
            inside = months_inside(there, name)
            if not inside:
                continue
            hard, soft = touched(rows, s, name)
            why = 'не монета' if s in NOT_COINS else 'уже видели: ' + ' '.join(hard) if hard else 'мало месяцев' if len(inside) < FULL_MONTHS else ''
            out.append([s, name, inside[0], inside[-1], ' '.join(soft), why])
    with open(HERE / 'split.csv', 'w', newline='', encoding='utf8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['монета', 'часть', 'первый месяц', 'последний месяц', 'проверяли полноту', 'не берём'])
        w.writerows(out)
    for name in PARTS:
        mine = [r for r in out if r[1] == name]
        print(name, len(mine), 'в архиве, подходят', sum(not r[5] for r in mine))


def table(name):
    with open(HERE / name, encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def unpack(raw):
    """Байты архива → строки свечей и был ли заголовок."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        lines = z.read(z.namelist()[0]).decode().split('\n')
    lines = [x.strip() for x in lines if x.strip()]
    headed = not lines[0].split(',')[0].isdigit()
    return lines[headed:], headed


def same_hours(quarters, hours, listed=None):
    """H1 архива против H1 из M15. Час, в котором монета вышла, не сверяем: его первую, неполную свечу M15 проверка отбрасывает."""
    made, born = {}, None if listed is None or listed % C.HOUR == 0 else listed - listed % C.HOUR
    hours = [r for r in hours if r[0] != born]
    for r in quarters:
        if r[0] - r[0] % C.HOUR == born:
            continue
        made.setdefault(r[0] - r[0] % C.HOUR, []).append(r)
    real = {r[0]: r for r in hours}
    for t, g in made.items():
        h = real.pop(t, None)
        want = [g[0][1], max(r[2] for r in g), min(r[3] for r in g), g[-1][4]]
        if h is None or h[1:5] != want or abs(h[5] - sum(r[5] for r in g)) > 3:             # candles.py округляет оборот до доллара
            return False
    return not any(r[5] for r in real.values())         # лишними бывают только пустые часы после снятия


def finger(rows):
    return hashlib.sha256('\n'.join(','.join(repr(x) for x in r[:5]) for r in rows).encode()).hexdigest()


def load(symbol, name, pool, files=None):
    """Полные свечи части либо Refused. files — куда сложить имя и текст файлов: только проверенные свечи и заголовок."""
    _, first, last = PARTS[name]
    got = C.load(symbol, '15m', first, last, pool)
    rows, check = got['rows'], got['check']
    a, b = rows[0][0], rows[-1][0]
    months = [m for m in C.span(first, last) if C.edge(m)[1] > a and C.edge(m)[0] <= b]
    full = [m for m in months if C.edge(m)[0] >= a and C.edge(m)[1] <= b + C.SIZE['15m']]
    hours = [r for p in pool.map(lambda m: C.bars(symbol, '1h', m), months) for r in p]
    still = sum(r[2] == r[3] for r in rows) / len(rows)
    bare = 0
    for m in months:
        for frame in ('15m', '1h'):
            lines, headed = unpack(C.read(f'{C.ROOT}klines/{symbol}/{frame}/{symbol}-{frame}-{m}.zip'))
            bare += not headed
            lines = [x for x in lines if a <= int(x.split(',')[0]) <= b]      # без неполного начала и пустого хвоста после снятия
            if files is not None and lines:
                files[f'{symbol}-{frame}-{m}'] = '\n'.join([HEADER] + lines) + '\n'
    why = 'мало полных месяцев' if len(full) < FULL_MONTHS else 'стоячих свечей много' if still > STILL else '' if same_hours(rows, hours, check['listed']) else 'H1 не сошёлся'
    stamp = lambda t: '' if t is None else dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
    return [symbol, name, stamp(a), stamp(b + C.SIZE['15m']), len(full), len(rows), f'{still:.4f}', stamp(check['listed']), stamp(check['ended']), bare, finger(rows), why]


COLS = ['монета', 'часть', 'с', 'до', 'полных месяцев', 'свечей', 'стоячих', 'вышла', 'снята', 'файлов без заголовка', 'отпечаток', 'не берём']


def verify():
    """Цены проходят только через память."""
    todo = [r for r in table('split.csv') if not r['не берём']]
    with futures.ThreadPoolExecutor(6) as pairs, futures.ThreadPoolExecutor(18) as pool:
        def one(r):
            try:
                return load(r['монета'], r['часть'], pool)
            except C.Refused as e:
                if e.code == 'network':
                    raise                               # сбой сети — не свойство монеты, таблицу не трогаем
                return [r['монета'], r['часть'], *[''] * 9, f'отказ: {e}']
        out = list(pairs.map(one, todo))
    with open(HERE / 'result.csv', 'w', newline='', encoding='utf8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(COLS)
        w.writerows(out)
    for name in PARTS:
        mine = [r for r in out if r[1] == name]
        good = [r for r in mine if not r[-1]]
        print(name, 'проверено', len(mine), 'годны', len(good), 'полных месяцев', sum(r[4] for r in good), 'снятых', sum(bool(r[8]) for r in good), 'файлов без заголовка', sum(r[9] for r in good))


def fetch(name, folder, reason=''):
    if name not in PARTS:
        raise SystemExit('Часть: ' + ', '.join(PARTS))
    if name != 'учёба' and len(reason.split()) < 2:
        raise SystemExit(f'«{name}» закрыт до экзамена. Если экзамен начался, третьим словом напиши, кто и зачем открывает.')
    folder = Path(folder)
    folder.mkdir()                                      # старую папку не трогаем
    if name != 'учёба':
        with open(HERE / 'opened.txt', 'a', encoding='utf8') as f:
            f.write(f'{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC · {name} · {" ".join(reason.split())}\n')
        print('Записано в opened.txt. Отправь его в GitHub.')
    todo, bad = [r for r in table('result.csv') if r['часть'] == name and not r['не берём']], 0
    with futures.ThreadPoolExecutor(6) as pairs, futures.ThreadPoolExecutor(18) as pool:
        def one(r):
            files = {}
            try:
                got = load(r['монета'], name, pool, files)
            except C.Refused as e:
                return r['монета'], str(e)
            if got[10] != r['отпечаток'] or got[11]:
                return r['монета'], got[11] or 'не совпало с записанным'
            for k, text in files.items():
                with zipfile.ZipFile(folder / f'{k}.zip', 'w', zipfile.ZIP_DEFLATED) as z:
                    z.writestr(f'{k}.csv', text)
            return r['монета'], ''
        for symbol, why in pairs.map(one, todo):
            if why:
                bad += 1
                print(symbol, 'НЕ СОХРАНЕНА:', why)
    print(name, 'монет', len(todo), 'не прошло', bad)
    if bad:
        raise SystemExit(1)


if __name__ == '__main__':
    todo = {'split': split, 'verify': verify, 'fetch': fetch}.get(sys.argv[1] if len(sys.argv) > 1 else '')
    if not todo:
        raise SystemExit(__doc__)
    try:
        todo(*sys.argv[2:])
    except C.Refused as e:
        raise SystemExit('ОТКАЗ ' + str(e))
