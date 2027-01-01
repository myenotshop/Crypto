"""python3 oracle.py НОВЫЙ_core — свой счёт правил DATA01 против candles.py на случайных коротких рядах, без сети. Написан по CONDITIONS, IDLE и FUNDING."""
import collections, random, sys
from decimal import Decimal as D
from unittest.mock import patch
sys.path.insert(0, sys.argv[1]); import candles as C
R = random.Random(20270102); M, Q, H = 60000, 900000, 3600000; T, END = C.edge('2024-01'); n = collections.Counter()
GOODN = lambda x: type(x) in (int, float, D) and x == x and abs(x) != float('inf')

def good(b, size):
    """Свеча верна сама по себе."""
    return (isinstance(b, (list, tuple)) and len(b) == 7 and type(b[0]) is int and type(b[6]) is int and all(map(GOODN, b[1:6]))
            and b[0] % size == 0 and b[6] == b[0] + size - 1 and b[2] >= b[1] >= b[3] > 0 and b[2] >= b[4] >= b[3] and b[5] >= 0)

def series(raw, size, a, b, holes=False):
    """Верный ряд → свечи без копий, иначе None. Дыры разрешены, только если их проверит спрашивающий."""
    out = []
    for x in raw:
        if not good(x, size) or not a <= x[0] < b: return None
        if out and x == out[-1]: continue
        if out and (x[0] <= out[-1][0] or not holes and x[0] != out[-1][0] + size): return None
        out.append(x)
    return out or None

def spoil(raw):
    raw = [list(x) for x in raw]
    for _ in range(R.choice((0, 0, 1, 1, 2))):
        i = R.randrange(len(raw)); k = R.randrange(11)
        if len(raw[i]) < 7 or not all(type(v) in (int, D) for v in raw[i]): continue      # уже испорчена
        if k == 0: raw.insert(i, list(raw[i]))
        elif k == 1: raw.insert(i, list(raw[i])); raw[i][R.randrange(1, 6)] += D('1e-25')
        elif k == 2 and len(raw) > 2: del raw[i]
        elif k == 3: j = R.randrange(len(raw)); raw[i], raw[j] = raw[j], raw[i]
        elif k == 4: raw[i][R.randrange(7)] = R.choice((True, None, '1', D('NaN'), float('inf'), D(-1)))
        elif k == 5: raw[i][6] += R.choice((-1, 1))
        elif k == 6: raw[i][0] += R.choice((1, -M))
        elif k == 7: raw[i][5] = D('0.49')
        elif k == 8: raw[i][3] = raw[i][2] + 1
        elif k == 9: raw[i] = raw[i][:6]
        else: raw[i][2] = raw[i][4] = raw[i][1]; raw[i][3] = raw[i][1]
    return raw

def ask(f):
    try: return f()
    except C.Refused as e: return e.code

def candle(t, size, v): return [t, D('1.5'), D(2), D(1), D('1.2'), v, t + size - 1]

for _ in range(60000):                                                            # M15: окно, листинг, конец торгов
    k = R.randint(1, 8); end = T + k * Q; listed = R.choice((None, None, T + R.randrange(0, k * 15) * M)); ended = R.choice((None, None, T + R.randrange(1, k * 15 + 1) * M))
    dead = lambda t: ended is not None and t >= ended
    raw = spoil([candle(t, Q, D(0) if dead(t) or R.random() < .1 else D(5)) for t in range(T if listed is None or R.random() < .5 else listed // Q * Q, end, Q)] or [candle(T, Q, D(1))])
    first = T if listed is None else -(-listed // Q) * Q; stop = end if ended is None else -(-ended // Q) * Q
    got, s = ask(lambda: C.complete(raw, '15m', T, end, end, listed, ended)), series(raw, Q, T, end, True)
    want = s is not None and first < stop
    if want:
        early = [x for x in s if x[0] < first]; body = [x for x in s if first <= x[0] < stop]; tail = [x for x in s if x[0] >= stop]
        want = all(x[0] + Q > listed for x in early) and not any(x[5] for x in tail) and [x[0] for x in body] == list(range(first, stop, Q)) and bool(ended is None or body[-1][5])
    n['M15 принят' if want else 'M15 отказ'] += 1
    assert want == isinstance(got, tuple), (raw, listed, ended, got)
    if want: assert got[0] == [[x[0], *map(float, x[1:6])] for x in body] and got[1]['copies_removed'] == len(raw) - len(s), raw

with patch.object(C, 'IDLE', 5 * M):                                              # доказательства по M1: сутки сжаты до пяти минут
    for _ in range(60000):
        k = R.randint(1, 14); last = R.randrange(k); raw = spoil([candle(T + i * M, M, D(int(i <= last and (i == last or R.random() < .7)))) for i in range(k)])
        s = series(raw, M, T, END)
        with patch.object(C, 'bars', return_value=raw), patch.object(C, 'months', return_value=['2024-01']), patch.object(C, 'read', return_value=b'<Key>x/X-1m-2024-01.zip</Key>'):
            b, d = ask(lambda: C.birth('X', '2024-01')), ask(lambda: C.death('X', '2024-01', '2024-01'))
        assert b == s[0][0] if s else type(b) is str, (raw, b)
        traded = [x[0] for x in s if x[5]] if s else []; ok = bool(traded) and s[-1][0] - traded[-1] >= 5 * M
        n['M1 снятие доказано' if ok else 'M1 нет'] += 1
        assert d == traded[-1] + M if ok else type(d) is str, (raw, d)

for _ in range(60000):                                                            # ставки с постоянным шагом
    h = R.choice((1, 2, 4, 8)); k = R.randint(1, 6); end = T + k * h * H; raw = [[T + i * h * H + R.choice((0, 0, 7, -900)), h, D('0.0001')] for i in range(k)]; clean = [list(x) for x in raw]; i = R.randrange(k); z = R.randrange(9); want = True
    if z == 1: raw.insert(i, list(raw[i]))
    elif z == 2: raw.insert(i, [*raw[i][:2], D('0.0001') + D('1e-25')]); want = False
    elif z == 3: del raw[i]; want = False
    elif z == 4: raw[i][2] = R.choice((True, None, '0', D(1), D(-1), D('NaN'), float('inf'))); want = False
    elif z == 5: raw[i][0] += R.choice((1901, -1901)); want = False
    elif z == 6: raw[i] = raw[i][:2]; want = False
    elif z == 7: raw[i][R.randrange(2)] = R.choice((True, 1.5, None)); want = False
    got = ask(lambda: C.payments(raw, T, end)); n['ставки ' + ('приняты' if want else 'отказ')] += 1
    assert want == isinstance(got, tuple), (raw, end, got)
    if want: assert got[0] == [[x[0], float(x[2])] for x in clean], raw
print('расхождений 0', dict(n))
