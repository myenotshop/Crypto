"""Отбор SCR-001 0.1 по пятиминуткам: общие расчёты. Только стандартная библиотека."""
import csv, datetime as dt, io, math, pathlib, statistics, zipfile
from decimal import Decimal as D

DAYS = ['2026-01-17', '2026-01-31', '2026-02-04', '2026-02-08', '2026-03-08', '2026-03-18',
        '2026-04-06', '2026-04-19', '2026-05-14', '2026-05-22', '2026-06-05', '2026-06-29']
RESERVE = '2026-07-01'
STEP = 300_000
N = 288                      # пятиминуток в сутках
MIN24, MIN5, RATIO, RANGE = 10_000_000, 100_000, 2, 1

def prev_day(d): return (dt.date.fromisoformat(d) - dt.timedelta(1)).isoformat()
def ms(d): return int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp() * 1000)

def read_zip(data):
    """Строки свечей архива Binance: (открытие мс, o, h, l, c, оборот USDT) — цены и оборот строками."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        text = z.read(z.namelist()[0]).decode()
    return [(int(r[0]), r[1], r[2], r[3], r[4], r[7]) for r in csv.reader(io.StringIO(text)) if r and r[0].isdigit()]

def series(rows, start, count):
    """Ряд по сетке времени: пропуск — None. Повтор метки или время вне сетки — ошибка, а не тихая замена."""
    out = [None] * count
    for t, *v in rows:
        i, rest = divmod(t - start, STEP)
        if rest or not 0 <= i < count: raise ValueError(f'свеча вне сетки: {t}')
        if out[i] is not None: raise ValueError(f'повтор свечи: {t}')
        out[i] = tuple(map(float, v))
    return out

def ge(a, b, k):
    """a ≥ b·k. Рядом с границей пересчёт в десятичных числах, чтобы двоичное округление не меняло ответ."""
    if abs(a - b * k) > 1e-9 * max(abs(a), abs(b * k), 1e-300): return a >= b * k
    return D(repr(a)) >= D(repr(b)) * k

def valid(b):
    o, h, l, c, q = b
    return min(b[:4]) > 0 and h >= max(o, c) and l <= min(o, c) and q >= 0 and all(map(math.isfinite, b))

def status(bars, i, t24):
    """Состояние на границе T = начало блока i. Видны только блоки до i. Спред и возраст котировки архиву неизвестны."""
    w = bars[max(0, i - 13):i]
    if len(w) < 13 or None in w: return 'gap'
    if not all(map(valid, w)): return 'invalid'
    med = statistics.median(b[4] for b in w[:12])
    if med <= 0: return 'invalid'
    o, h, l, c, q = w[12]
    if t24 < MIN24: return 'low_24h'
    if q < MIN5: return 'low_5m'
    if not ge(q, med, RATIO): return 'normal_volume'
    if D(repr(h)) - D(repr(l)) < D(repr(o)) * RANGE / 100: return 'narrow_range'
    return 'candle_pass'

def turnovers(bars):
    """t24[i] — оборот блоков [i−288, i)."""
    p = [0.0]
    for b in bars: p.append(p[-1] + (b[4] if b else 0.0))
    return [p[i] - p[max(0, i - N)] for i in range(len(bars) + 1)]

def excursion(bars, i, length=72):
    """Ход от открытия блока i за length блоков: (вверх %, вниз %, итог %). Нет полного окна — None."""
    w = bars[i:i + length]
    if len(w) < length or None in w: return None
    o = w[0][0]
    return 100 * (max(b[1] for b in w) / o - 1), 100 * (1 - min(b[2] for b in w) / o), 100 * (w[-1][3] / o - 1)

def classes(path=pathlib.Path(__file__).with_name('classes.csv')):
    with open(path, encoding='utf8') as f: return {r['symbol']: r['contract'] for r in csv.DictReader(f, delimiter=';')}
