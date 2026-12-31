"""Второй расчёт ответа по множествам дней: все окна на 8 днях, случайные реестры до трёх записей. Около 20 с."""
import datetime as dt, random, collections
import seen
D = [f'2026-12-{d:02d}' for d in range(27, 32)] + ['2027-01-01', '2027-01-02', '2027-01-03', '2027-01-04']
ASOF = 5; rnd = random.Random(1); n = collections.Counter(); seen.NEAR_DAYS = 2

def expect(rows, c, a, b, now):
    win = set(range(a, b)); hit, vague, gaps, other = [], 0, [], 0
    for coins, s, e, lv in rows:
        days = set(range(s if s is not None else -99, e if e is not None else ASOF)); same = coins == '*' or c in coins
        known = s is not None and e is not None
        if win & days:
            if known: hit += [lv] * same; other += not same
            else: vague += same
        elif same: gaps.append(min((abs(x - y) - 1 for x in win for y in days), default=max(0, a - ASOF)))
    if hit: return 'видели', min(hit, key=seen.LEVELS.index)
    if a >= ASOF: return ('реестр устарел' if a < now else 'ещё не наступило'), None
    if vague: return 'возможно видели, даты неизвестны', None
    if any(g < 2 for g in gaps): return 'видели соседнее', None
    return ('видели другую монету за это время' if other else 'нет записи'), None

for _ in range(6000):
    rows = []
    for _ in range(rnd.randint(0, 3)):
        s, e = sorted(rnd.sample(range(9), 2)); s, e = (None if rnd.random() < .2 else s), (None if rnd.random() < .2 else e)
        if e is None and s is not None and s >= ASOF: continue       # начало позже даты реестра load не примет
        rows.append((rnd.choice(['*', 'BTC', 'ETH', 'BTC ETH']), s, e, rnd.choice(seen.LEVELS)))
    made = [dict(id=str(i), who='', symbols=c, series='', start='' if s is None else D[s], end='' if e is None else D[e], level=l, source='x',
                 coins=None if c == '*' else frozenset(c.split()), a=None if s is None else seen.when(D[s]), b=None if e is None else seen.when(D[e])) for i, (c, s, e, l) in enumerate(rows)]
    for _ in range(12):
        a, b = sorted(rnd.sample(range(9), 2)); now = rnd.randrange(4, 9)
        r = seen.ask(made, 'BTC', D[a], D[b], D[ASOF], D[now]); want = expect(rows, 'BTC', a, b, now); n[want[0]] += 1
        assert (r['verdict'], r['level']) == want, (rows, a, b, now, r['verdict'], r['level'], want)
print(sum(n.values()), 'сравнений, расхождений 0', dict(n))
