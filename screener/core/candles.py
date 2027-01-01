"""История свечей Binance USDT-M: полная или никакой. Условия: tools/data01 в ветке claude/enot-data-check.

python3 candles.py BTCUSDT,ENAUSDT 15m 2024-01 2026-06 НОВАЯ_ПАПКА

Папка появляется, только если проверку прошли все монеты. Файлы монет те же, что были у history.py months,
отчёт о проверке рядом в check.jsonl.
Время в миллисекундах UTC. Июль–декабрь 2026 закрыты.
"""
import concurrent.futures as futures
import datetime as dt
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT = 'https://data.binance.vision/data/futures/um/monthly/'
INDEX = 'https://s3-ap-northeast-1.amazonaws.com/data.binance.vision'
CLOSED_FROM = '2026-07'
MINUTE = 60000
HOUR = 60 * MINUTE
IDLE = 24 * HOUR
SIZE = {'1m': MINUTE, '3m': 3 * MINUTE, '5m': 5 * MINUTE, '15m': 15 * MINUTE,
        '1h': 60 * MINUTE, '4h': 240 * MINUTE, '1d': 1440 * MINUTE}


class Refused(Exception):
    """Данные не подтверждены. code — вид ошибки, at — время свечи."""

    def __init__(self, code, at=None, note=''):
        self.code, self.at = code, at
        super().__init__(f'{code} {"" if at is None else at} {note}'.strip())


def number(x):
    """Допустимо и после перевода в Number. bool в Python равен 0/1, но числом архива не является."""
    if type(x) not in (int, float, Decimal):
        return False
    try:
        value = float(x)
    except (OverflowError, ValueError):
        return False
    return math.isfinite(value) and (value != 0 or x == 0)


def checked(raw, size, start, end):
    """Единая проверка свечей и доказательств M1. Дубли сравниваем до приведения к float."""
    last = None
    for bar in raw:
        if not isinstance(bar, (list, tuple)) or len(bar) != 7:
            raise Refused('unreadable')
        t, o, h, l, c, turnover, close = bar
        if type(t) is not int or t % size:
            raise Refused('grid', t)
        if not start <= t < end:
            raise Refused('outside', t)
        if last is not None and t < last[0]:
            raise Refused('order', t)
        if type(close) is not int:
            raise Refused('unclosed', t)
        if not all(map(number, bar[1:6])):
            raise Refused('values', t)
        if last is not None and t == last[0]:
            if list(bar) != list(last):
                raise Refused('conflict', t)
            yield bar, True
            continue
        if close != t + size - 1:
            raise Refused('unclosed', t)
        if not (0 < l <= min(o, c) <= max(o, c) <= h and turnover >= 0):
            raise Refused('values', t)
        last = bar
        yield bar, False


def complete(raw, frame, start, end, now, listed=None, ended=None):
    """raw: [начало, O, H, L, C, оборот, конец]. Возвращает свечи окна [start, end) и отчёт либо Refused.

    listed — отдельно подтверждённое время первой минуты торгов. Без него позднее начало считается потерей.
    ended — отдельно подтверждённый конец торгов. После него допускаются только пустые свечи, они отбрасываются.
    """
    size = SIZE[frame]
    if (type(start) is not int or type(end) is not int or not number(now)
            or any(type(t) is not int for t in (listed, ended) if t is not None)):
        raise Refused('window')
    if start % size or end % size or start >= end:
        raise Refused('window')
    if end > now:
        raise Refused('window_open', end)
    first = start if listed is None else max(start, -(-listed // size) * size)
    if first >= end:
        raise Refused('not_listed', listed)
    stop = end if ended is None else min(end, -(-ended // size) * size)
    if stop <= first:
        raise Refused('ended_before', ended)
    rows, copies, partial, dead = [], 0, 0, 0
    for bar, duplicate in checked(raw, size, start, end):
        if duplicate:
            copies += 1
            continue
        t, turnover = bar[0], bar[5]
        if t < first:
            if t + size <= listed:
                raise Refused('before_listing', t)
            partial += 1                          # минуты до листинга в этой свече не существовали
            continue
        if t >= stop:
            if turnover:
                raise Refused('after_end', t)
            dead += 1
            continue
        want = rows[-1][0] + size if rows else first
        if t != want:
            raise Refused('missing', want, f'нет свечей: {(t - want) // size}')
        rows.append([t, *map(float, bar[1:6])])
    want = rows[-1][0] + size if rows else first
    if want != stop:
        raise Refused('missing', want, f'нет свечей: {(stop - want) // size}')
    if ended is not None and ended <= end and not rows[-1][5]:
        raise Refused('end_mismatch', rows[-1][0])      # в свече последней сделки сделок нет
    quiet = longest = 0
    for r in rows:
        quiet = 0 if r[5] else quiet + size
        longest = max(longest, quiet)
        if quiet >= IDLE:                         # архив пишет пустые свечи и после конца торгов, см. IDLE.md
            raise Refused('no_trades', r[0] + size - quiet)
    return rows, {'frame': frame, 'start': start, 'end': end, 'first': first, 'listed': listed,
                  'bars': len(rows), 'longest_idle_hours': longest / HOUR, 'copies_removed': copies, 'partial_listing_removed': partial,
                  'ended': ended, 'dead_removed': dead}


def payments(raw, start, end, listed=None):
    """raw: [время, интервал в часах, ставка] → [[время, ставка]] окна [start, end) и отчёт либо Refused. Условия в FUNDING.md."""
    if (type(start) is not int or type(end) is not int or start >= end
            or listed is not None and type(listed) is not int):
        raise Refused('funding_window')
    rows, copies, unsure, last, slot = [], 0, [], None, None
    for item in raw:
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            raise Refused('unreadable')
        t, hours, rate = item
        if type(t) is not int or type(hours) is not int:
            raise Refused('funding_grid', t)
        at = (t + HOUR // 2) // HOUR * HOUR
        if hours not in (1, 2, 4, 8) or abs(t - at) > 1000 or at % (hours * HOUR):
            raise Refused('funding_grid', t)
        if not start <= at < end:
            raise Refused('funding_outside', t)
        if not number(rate) or not abs(float(rate)) < 1:
            raise Refused('funding_values', t)
        if last is None:
            first = start if listed is None or listed <= start else (listed // (hours * HOUR) + 1) * hours * HOUR
            if at != first:
                raise Refused('funding_missing', first)
        elif at < slot:
            raise Refused('funding_order', t)
        elif at == slot:
            if list(item) != list(last):
                raise Refused('funding_conflict', t)
            copies += 1
            continue
        else:
            gap = (at - slot) // HOUR
            step = hours * HOUR
            if at not in (slot + last[1] * HOUR, (slot // step + 1) * step):
                raise Refused('funding_missing', slot + min(last[1], hours) * HOUR)
            if gap > min(last[1], hours):
                unsure.append(at)                 # интервал сменился, потерю внутри исключить нельзя
        rows.append([t, float(rate)])
        last, slot = item, at
    if last is None:
        # Вышла перед самым концом окна: при самом длинном шаге первый платёж уже за ним.
        if listed is not None and listed > start and (listed // (8 * HOUR) + 1) * 8 * HOUR >= end:
            return rows, {'payments': 0, 'copies_removed': 0, 'interval_change_unsure': [end]}
        raise Refused('funding_missing', start)
    if end - slot > last[1] * HOUR:
        raise Refused('funding_missing', slot + last[1] * HOUR)
    return rows, {'payments': len(rows), 'copies_removed': copies, 'interval_change_unsure': unsure}


def available(rows, frame, now):
    """Только свечи, закрытые к моменту now. Время доставки по сети сюда не входит."""
    return [r for r in rows if r[0] + SIZE[frame] <= now]


def group(rows, small, big):
    """Старшие свечи из полных наборов младших. Неполные края не выдаются."""
    size, step = SIZE[big], SIZE[small]
    if size % step or size <= step:
        raise Refused('frame')
    for a, b in zip(rows, rows[1:]):
        if b[0] - a[0] != step:
            raise Refused('missing', a[0] + step)
    count, out = size // step, []
    at = next((i for i, r in enumerate(rows) if r[0] % size == 0), len(rows))
    for i in range(at, len(rows) - count + 1, count):
        g = rows[i:i + count]
        out.append([g[0][0], g[0][1], max(r[2] for r in g), min(r[3] for r in g), g[-1][4], sum(r[5] for r in g)])
    return out


def edge(month):
    """Начало месяца и начало следующего."""
    y, m = map(int, month.split('-'))
    ms = lambda y, m: int(dt.datetime(y, m, 1, tzinfo=dt.timezone.utc).timestamp()) * 1000
    return ms(y, m), ms(y + m // 12, m % 12 + 1)


def span(first, last):
    for m in (first, last):
        if not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', m):
            raise Refused('month', None, m)
    if last >= CLOSED_FROM or first > last:
        raise Refused('closed_period', None, f'{first}..{last}')
    out = [first]
    while out[-1] < last:
        y, m = map(int, out[-1].split('-'))
        out.append(f'{y + m // 12}-{m % 12 + 1:02d}')
    return out


def read(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise Refused('file', None, f'{e.code} {url}')
        except OSError:
            pass
        time.sleep(2 ** attempt)
    raise Refused('network', None, url)


def table(kind, name):
    """CSV из архива: сверены имя, SHA256 и единственный файл внутри."""
    url = f'{ROOT}{kind}/{name}.zip'
    note, data = read(url + '.CHECKSUM').decode().split(), read(url)
    if len(note) != 2 or note[1].lstrip('*') != name + '.zip' or hashlib.sha256(data).hexdigest() != note[0].lower():
        raise Refused('checksum', None, name)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if z.namelist() != [name + '.csv']:
                raise Refused('member', None, name)
            lines = z.read(name + '.csv').decode().splitlines()
    except (zipfile.BadZipFile, UnicodeDecodeError):
        raise Refused('member', None, name)
    rows = [line.split(',') for line in lines if line]
    return rows[1:] if rows and rows[0][0] in ('open_time', 'calc_time') else rows


def integer(text):
    if type(text) is not str or not text.isascii() or not text.isdecimal():
        raise ValueError
    return int(text)


def decimal(text):
    # CSV содержит строки. Decimal(True) дал бы 1, а не отказ.
    if type(text) is not str or '_' in text:
        raise ValueError
    return Decimal(text)


def bars(symbol, frame, month):
    try:
        return [[integer(r[0]), *map(decimal, r[1:5]), decimal(r[7]), integer(r[6])]
                for r in table(f'klines/{symbol}/{frame}', f'{symbol}-{frame}-{month}')]
    except (ValueError, IndexError, InvalidOperation, TypeError):
        raise Refused('unreadable', None, f'{symbol} {frame} {month}')


def rates(symbol, month):
    try:
        return [[integer(r[0]), integer(r[1]), decimal(r[2])]
                for r in table(f'fundingRate/{symbol}', f'{symbol}-fundingRate-{month}')]
    except (ValueError, IndexError, InvalidOperation, TypeError):
        raise Refused('unreadable', None, f'{symbol} ставки {month}')


def minutes(symbol, month, copies=None):
    """Для доказательства проверяем весь месяц без дыр внутри. Пустой хвост допустим."""
    rows, count = [], 0
    for bar, duplicate in checked(bars(symbol, '1m', month), MINUTE, *edge(month)):
        if duplicate:
            count += 1
            continue
        if rows and bar[0] != rows[-1][0] + MINUTE:
            raise Refused('missing', rows[-1][0] + MINUTE, 'M1')
        rows.append(bar)
    if not rows:
        raise Refused('unreadable', None, f'{symbol} M1 {month}')
    if copies is not None and count:
        copies[month] = count                  # один месяц может подтверждать обе границы
    return rows


def birth(symbol, first, copies=None):
    """Первая минута торгов, если архив M1 начинается не раньше месяца first. Иначе None: торги шли раньше.

    Другой файл, но тот же источник: общую потерю в M1 и в нужном интервале это не увидит.
    """
    query = urllib.parse.urlencode({'prefix': f'data/futures/um/monthly/klines/{symbol}/1m/', 'max-keys': 2})
    month = re.search(rf'<Key>[^<]*/{symbol}-1m-(\d{{4}}-\d\d)\.zip</Key>', read(f'{INDEX}?{query}').decode())
    if not month:
        raise Refused('file', None, 'нет архива M1 ' + symbol)
    month = month[1]
    if month < first:
        return None
    if month >= CLOSED_FROM:
        raise Refused('not_listed', None, symbol)
    raw = minutes(symbol, month, copies)
    return raw[0][0]


def months(symbol, frame):
    """Месяцы, которые есть в архиве."""
    query = urllib.parse.urlencode({'prefix': f'data/futures/um/monthly/klines/{symbol}/{frame}/', 'max-keys': 1000})
    return re.findall(rf'<Key>[^<]*/{symbol}-{frame}-(\d{{4}}-\d\d)\.zip</Key>', read(f'{INDEX}?{query}').decode())


def death(symbol, first, last, copies=None):
    """Конец последней минуты со сделкой, если после неё не меньше суток пустых минут до конца окна или архива."""
    after = tail = None
    for month in reversed([m for m in months(symbol, '1m') if first <= m <= last]):
        raw = minutes(symbol, month, copies)
        if after is not None and after - raw[-1][0] != MINUTE:
            raise Refused('missing', raw[-1][0] + MINUTE, 'M1')
        tail = tail or raw[-1][0] + MINUTE
        after = raw[0][0]
        traded = [r[0] for r in raw if r[5]]
        if traded:
            ended = traded[-1] + MINUTE
            if tail - ended < IDLE:
                raise Refused('end_unproven', ended)
            return ended
    raise Refused('no_trades', edge(first)[0])


def load(symbol, frame, first, last, pool):
    names = span(first, last)
    copies = {}
    listed = birth(symbol, first, copies)
    if listed is not None:
        names = [m for m in names if edge(m)[1] > listed]
    there = months(symbol, frame)
    if there and there[-1] < last:                # архив монеты кончился: хвост проверит death
        names = [m for m in names if m <= there[-1]]
    raw = [r for part in pool.map(lambda m: bars(symbol, frame, m), names) for r in part]
    start, end = edge(first)[0], edge(last)[1]
    try:
        rows, report = complete(raw, frame, start, end, time.time() * 1000, listed)
    except Refused as e:
        if e.code not in ('no_trades', 'missing'):
            raise
        try:
            ended = death(symbol, first, last, copies)
        except Refused as why:
            if why.code == 'network':
                raise
            raise e                               # снятие не подтверждено, причина прежняя
        rows, report = complete(raw, frame, start, end, time.time() * 1000, listed, ended)
    if copies:
        report['m1_copies_removed'] = copies
    if report['ended'] is not None:
        end = report['ended']
        names = [m for m in names if edge(m)[0] < end]
    raw = [r for part in pool.map(lambda m: rates(symbol, m), names) for r in part]
    if report['ended'] is not None:
        raw = [r for r in raw if r[0] < end]
    fund, report['funding'] = payments(raw, start, end, listed)
    # Trade.finish skips zero turnover. Preserve fractions, including 0 < turnover <= 0.5.
    for r in rows:
        if r[5].is_integer():
            r[5] = int(r[5])
    return {'symbol': symbol, 'rows': rows, 'funding': fund, 'check': report}


def main(symbols, frame, first, last, folder):
    symbols = symbols.split(',')
    if frame not in SIZE or len(set(symbols)) != len(symbols) or not all(re.fullmatch('[A-Z0-9]+USDT', s) for s in symbols):
        raise SystemExit(__doc__)
    if os.path.exists(folder):
        raise SystemExit('Папка уже есть, старые данные не трогаю: ' + folder)
    done, bad = [], 0
    with futures.ThreadPoolExecutor(12) as pool:
        for s in symbols:
            try:
                done.append(load(s, frame, first, last, pool))
                print(s, 'полно', json.dumps(done[-1]['check'], ensure_ascii=False), flush=True)
            except Refused as e:
                bad += 1
                print(s, 'ОТКАЗ', e, flush=True)
    if bad:
        raise SystemExit(f'Не прошли: {bad} из {len(symbols)}. Ничего не записано.')
    parent = os.path.dirname(os.path.abspath(folder))
    os.makedirs(parent, exist_ok=True)
    temp = tempfile.mkdtemp(dir=parent, prefix='.candles-')
    try:
        for d in done:
            with open(os.path.join(temp, d['symbol'] + '.json'), 'w', encoding='utf8') as f:
                json.dump({k: d[k] for k in ('symbol', 'rows', 'funding')}, f, separators=(',', ':'))
        with open(os.path.join(temp, 'check.jsonl'), 'w', encoding='utf8') as f:
            f.writelines(json.dumps({'symbol': d['symbol'], **d['check']}) + '\n' for d in done)
        os.rename(temp, folder)
    finally:
        shutil.rmtree(temp, ignore_errors=True)


if __name__ == '__main__':
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    try:
        main(*sys.argv[1:])
    except Refused as e:
        raise SystemExit('ОТКАЗ ' + str(e))
