"""Покрытие и сравнение с контролем по PROTOCOL.md. python coverage.py ПАПКА_ДАННЫХ ПАПКА_ИТОГОВ"""
import collections, concurrent.futures as cf, csv, json, math, pathlib, random, sys
import sel
FIRST, LAST = sel.N + 1, sel.N + 215          # границы 00:05…17:55 UTC
GRID = range(sel.N + 72, sel.N + 205, 12)     # 06:00…17:00 каждый час
H, MOVE, COST = 72, 3.0, 0.14

def moved(e): return max(e[:2]) >= MOVE - 1e-9      # ровно 3 % в двоичных числах бывает 2,9999999999999996

def ideas(passed, first, last):
    return [i for i in sorted(passed) if first <= i <= last and i - 1 not in passed]

def independent(starts):
    out = []
    for i in starts:
        if not out or i >= out[-1] + H: out.append(i)
    return out

def prepare(bars):
    t24 = sel.turnovers(bars); st = [sel.status(bars, i, t24[i]) for i in range(len(bars) + 1)]
    r, n = [0.0], [0]
    for b in bars: r.append(r[-1] + (100 * (b[1] - b[2]) / b[0] if b else 0)); n.append(n[-1] + (b is not None))
    vol = [None] * len(st)
    for i in range(H + 1, len(st)):           # 72 блока до сигнального, сам сигнальный блок не входит
        if n[i - 1] - n[i - 1 - H] == H: vol[i] = (r[i - 1] - r[i - 1 - H]) / H
    return {'bars': bars, 't24': t24, 'vol': vol, 'st': st, 'pass': {i for i, s in enumerate(st) if s == 'candle_pass'},
            'uni': {i for i, s in enumerate(st) if s not in ('gap', 'invalid', 'low_24h')}}

def match(sym, i, all_):
    me, best = all_[sym], None
    if not me['vol'][i]: return None
    for s in sorted(all_):
        x = all_[s]
        if s == sym or i not in x['uni'] or not x['vol'][i] or any(j in x['pass'] for j in range(i - H + 1, i + 1)): continue
        dv, dt = abs(math.log(x['vol'][i] / me['vol'][i])), abs(math.log(x['t24'][i] / me['t24'][i]))
        if dv <= .25 and dt <= math.log(3) and (best is None or (dv, dt) < best[0]): best = ((dv, dt), s)
    return best and best[1]

def boot(days, f, n=10000):
    """Повторная выборка целых дней; f получает список ключей дней."""
    rnd = random.Random(20261222); ks = sorted(days); v = []
    for _ in range(n):
        x = f([rnd.choice(ks) for _ in ks])
        if x is not None: v.append(x)
    v.sort(); return [round(v[int(.025 * len(v))], 3), round(v[int(.975 * len(v)) - 1], 3)]

def ratio(d, num, den):
    def f(ks):
        b = sum(d[k][den] for k in ks); return 100 * sum(d[k][num] for k in ks) / b if b else None
    return f

def one_day(data, d, listed):
    load, sig, grid, lost = [], [], [], collections.Counter()
    a, start = {}, sel.ms(sel.prev_day(d))
    for r in listed:
        if r['day'] != d or r['loaded'] != '1': continue
        rows, absent = [], 0
        for x in (sel.prev_day(d), d):
            f = data / f"{r['symbol']}-5m-{x}.zip"
            if f.exists(): rows += sel.read_zip(f.read_bytes())
            else: absent += 1
        if absent: lost['нет дневного файла 5m'] += 1
        a[r['symbol']] = prepare(sel.series(rows, start, 2 * sel.N))
    n_ideas = 0; coins = set(); n_ind = 0
    for s, x in a.items():
        q = ideas(x['pass'], FIRST, LAST); n_ideas += len(q)
        if q: coins.add(s)
        for i in independent(q):
            n_ind += 1; e, e0 = sel.excursion(x['bars'], i + 1), sel.excursion(x['bars'], i)
            if e is None or e0 is None: lost['сигнал без окна 6 ч'] += 1; continue
            b = x['bars'][i - 1]; side = (b[3] > b[0]) - (b[3] < b[0]); c = match(s, i, a)
            ce = c and sel.excursion(a[c]['bars'], i + 1); c0 = c and sel.excursion(a[c]['bars'], i)
            if c and (ce is None or c0 is None): lost['контроль без окна 6 ч'] += 1; c = None
            sig.append(dict(day=d, T=start + i * sel.STEP, symbol=s, side=side, vol=x['vol'][i], up=e[0], down=e[1], end=e[2], hit=int(moved(e)), hit0=int(moved(e0)),
                            control=c or '', c_vol=a[c]['vol'][i] if c else '', c_hit=int(moved(ce)) if c else '', c_hit0=int(moved(c0)) if c else ''))
    load.append(dict(day=d, listed=sum(r['day'] == d for r in listed), unknown=sum(r['day'] == d and r['contract'] == 'неизвестен' for r in listed), checked=len(a),
                     liquid_noon=sum(sel.N + 144 in x['uni'] for x in a.values()), ideas_18h=n_ideas, independent_18h=n_ind, coins=len(coins)))
    for i in GRID:
        u = []
        for s, x in a.items():
            if i not in x['uni']: continue
            e = sel.excursion(x['bars'], i + 1)
            if e is None: lost['клетка сетки без окна 6 ч'] += 1; continue
            u.append((s, x, moved(e)))
        for h in (1, 3, 6):
            on = {s for s, x, _ in u if any(j in x['pass'] for j in range(i - 12 * h + 1, i + 1))}
            def rng(x):
                w = [b for b in x['bars'][i - 12 * h:i] if b]; return (max(b[1] for b in w) - min(b[2] for b in w)) / w[0][0]
            top = {s for s, _, _ in sorted(u, key=lambda z: (-rng(z[1]), z[0]))[:len(on)]}
            ev = {s for s, _, m in u if m}
            grid.append(dict(day=d, hour=(i - sel.N) // 12, back=h, n=len(u), events=len(ev), listed=len(on), both=len(on & ev), top_both=len(top & ev)))
    return load, sig, grid, lost

def main():
    data, out = map(pathlib.Path, sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True)
    listed = list(csv.DictReader(open(data / 'listed.csv', encoding='utf8'), delimiter=';'))
    load, sig, grid, lost = [], [], [], collections.Counter()
    with cf.ProcessPoolExecutor(4) as ex:
        for a, b, c, e in ex.map(one_day, [data] * len(sel.DAYS), sel.DAYS, [listed] * len(sel.DAYS)): load += a; sig += b; grid += c; lost.update(e)
    res = {'данные': {'дней': len(sel.DAYS), 'потери': dict(lost)}}
    k = sel.N / 215; dd = {r['day']: r for r in load}
    res['нагрузка в сутки'] = {'идей': round(k * sum(r['ideas_18h'] for r in load) / len(sel.DAYS)), 'независимых сигналов': round(k * sum(r['independent_18h'] for r in load) / len(sel.DAYS)), 'мин–макс независимых по дням': [round(k * f(r['independent_18h'] for r in load)) for f in (min, max)]}
    for h in (1, 3, 6):
        g = collections.defaultdict(collections.Counter)
        for r in grid:
            if r['back'] == h: g[r['day']].update({x: r[x] for x in ('n', 'events', 'listed', 'both', 'top_both')}); g[r['day']].update(off=r['n'] - r['listed'], off_ev=r['events'] - r['both'])
        def line(a, b): return [round(ratio(g, a, b)(list(g)), 1), boot(g, ratio(g, a, b))]
        def diff(ks): e = sum(g[x]['events'] for x in ks); return 100 * sum(g[x]['both'] - g[x]['top_both'] for x in ks) / e if e else None
        res[f'покрытие {h} ч'] = {'накрыто ходов ≥3 %, %': line('both', 'events'), 'монет в списке, %': line('listed', 'n'), 'ход случился у монет списка, %': line('both', 'listed'), 'ход случился вне списка, %': line('off_ev', 'off'),
            'накрыто сортировкой по размаху, %': line('top_both', 'events'), 'разница список − размах, п.п.': [round(diff(list(g)), 1), boot(g, diff)]}
    g = collections.defaultdict(collections.Counter)
    for r in sig:
        x = g[r['day']]; x.update(all=1, all_hit=r['hit'])
        if r['control']: x.update(n=1, hit=r['hit'], c=r['c_hit'], hit0=r['hit0'], c0=r['c_hit0'], d=r['hit'] - r['c_hit'], d0=r['hit0'] - r['c_hit0'])
        if r['side']:
            f, b = (r['up'], r['down']) if r['side'] > 0 else (r['down'], r['up'])
            x.update(s=1, fwd=int(moved([f])), back=int(moved([b]))); x['net'] += r['side'] * r['end'] - COST
    P = lambda a, b: [round(ratio(g, a, b)(list(g)), 1), boot(g, ratio(g, a, b))]
    net = lambda ks: sum(g[x]['net'] for x in ks) / max(1, sum(g[x]['s'] for x in ks))
    n = sum(x['n'] for x in g.values()); pos = sum(x['d'] > 0 for x in g.values()); main_ = P('d', 'n')
    vs = [(r['vol'], r['c_vol']) for r in sig if r['control']]
    res['сверх волатильности'] = {'независимых сигналов': len(sig), 'с подходящим контролем': n, 'разных контролей (монета+граница)': len({(r['control'], r['T']) for r in sig if r['control']}), 'средний прежний размах 5м, сигнал/контроль, %': [round(sum(a) / len(vs), 3) for a in zip(*vs)],
        'ход ≥3 % у сигналов, %': P('hit', 'n'), 'у контроля, %': P('c', 'n'), 'РАЗНИЦА, п.п.': main_, 'дней с плюсом': pos, 'то же при отсчёте от T, п.п.': P('d0', 'n'), 'все сигналы, включая без контроля, %': P('all_hit', 'all')}
    side = boot(g, net); res['сторона'] = {'сигналов': sum(x['s'] for x in g.values()), 'ход ≥3 % по направлению, %': P('fwd', 's'), 'против, %': P('back', 's'), 'средний итог 6 ч после 0,14 %, %': [round(net(list(g)), 3), side]}
    res['ответ по протоколу'] = {'добавляет к волатильности': main_[1][0] > 0 and pos >= 9, 'сторона есть': side[0] > 0}
    (out / 'summary.json').write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n', 'utf8')
    for name, rows in (('days', load), ('grid', grid), ('signals', sig)):
        with open(out / f'{name}.csv', 'w', encoding='utf8', newline='') as h:
            w = csv.DictWriter(h, rows[0], delimiter=';', lineterminator='\n'); w.writeheader(); w.writerows({a: round(b, 5) if isinstance(b, float) else b for a, b in r.items()} for r in rows)
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == '__main__': main()
