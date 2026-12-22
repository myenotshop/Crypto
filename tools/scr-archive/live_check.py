"""Живые срезы SLICE/0.1 против итоговых свечей на тех же границах.
  python live_check.py hourly СРЕЗ.ndjson [...] -- ЧАСОВЫЕ.json   — без новых загрузок: 12 подряд живых пятиминуток против часовой свечи
  python live_check.py pairs  СРЕЗ.ndjson [...] -- ПАПКА_АРХИВА   — полная сверка, когда разрешены 5m-файлы за дни срезов"""
import collections, json, pathlib, statistics, sys
import sel
LIVE_ONLY = ('wide_spread', 'stale')          # причины, которых в архиве нет
HOUR = 3_600_000

def read(paths):
    out = []
    for p in paths:
        for n, line in enumerate(open(p, encoding='utf8'), 1):
            if not line.strip(): continue
            r = json.loads(line)
            if not isinstance(r, dict) or r.get('v') != 'SLICE/0.1': raise ValueError(f'{p}:{n}: не запись SLICE/0.1')
            if r['kind'] == 'ok': out.append(r)
    return sorted(out, key=lambda r: r['key'])

def rows(r):
    for w in r['rows']: yield dict(zip(r['cols'], w))

def pair_blocks(recs, arch):
    """arch: символ → (время начала ряда, свечи). Каждая живая строка сверяется с блоком [T−5 мин, T)."""
    c = collections.Counter(); un = collections.Counter(); diff = []; dq = []; missed = collections.Counter()
    for r in recs:
        for x in rows(r):
            if x['q5'] is None: c['no_live'] += 1; continue
            if x['symbol'] not in arch: c['no_archive'] += 1; continue
            t0, bars = arch[x['symbol']]; i = (r['T'] - t0) // sel.STEP
            if not 13 <= i <= len(bars) or bars[i - 1] is None: c['no_archive'] += 1; continue
            t24 = sel.turnovers(bars)[i] if i >= sel.N else float(x['turnover24']); s = sel.status(bars, i, t24)
            b = bars[i - 1]; q = float(x['q5']); c['pairs'] += 1; dq.append(abs(b[4] - q) / b[4] * 100 if b[4] else 0)
            if any(float(x[k]) != v for k, v in zip(('open', 'high', 'low', 'close'), b)) or abs(b[4] - q) > 1e-6 * max(b[4], 1): diff.append((r['T'], (r['key'] - r['T']) // 1000, x['symbol']))
            if x['status'] in LIVE_ONLY: un[x['status']] += 1; missed[x['status']] += s == 'candle_pass'
            else: c['same_decision'] += (x['status'] == 'active') == (s == 'candle_pass'); c['comparable'] += 1; c['same_status'] += x['status'].replace('active', 'candle_pass') == s
    return {**{k: c[k] for k in ('pairs', 'comparable', 'same_decision', 'same_status', 'no_live', 'no_archive')}, 'unavailable': dict(un), 'unavailable_pass': dict(missed), 'diff': diff, 'q_diff_max_pct': max(dq, default=None)}

def hourly(recs, ref):
    """Сумма и крайние цены 12 живых блоков против часовой свечи, полученной позже."""
    live = collections.defaultdict(dict)
    for r in recs:
        for x in rows(r):
            if x['q5'] is not None: live[x['symbol']].setdefault(r['T'], (r, x))
    n = same_p = 0; dq = []; bad = []; dt = []; seen = set(); cross = [0, 0]
    for s, m in live.items():
        k = {h[0]: h for h in ref.get(s, {}).get('k', [])}
        for t, h in k.items():
            ts = [t + j * sel.STEP for j in range(1, 13)]
            if all(u in m for u in ts):
                w = [m[u][1] for u in ts]; n += 1; p = (float(w[0]['open']), max(float(x['high']) for x in w), min(float(x['low']) for x in w), float(w[-1]['close'])); q = sum(float(x['q5']) for x in w)
                ok = p == tuple(h[1:5]); same_p += ok; dq.append(100 * (q - h[5]) / h[5]); seen.add(t)
                if not ok or abs(dq[-1]) > .01: bad.append((s, t, ok, round(dq[-1], 4)))
        for t, (r, x) in m.items():
            w = [k.get(t - j * HOUR) for j in range(1, 25)]
            if t % HOUR == 0 and None not in w:
                q = sum(h[5] for h in w); dt.append(100 * abs(float(x['turnover24']) - q) / q); cross[0] += 1; cross[1] += (float(x['turnover24']) >= sel.MIN24) != (q >= sel.MIN24)
    A = [abs(x) for x in dq]
    return {'часовых окон по 12 блоков': n, 'разных часов': len(seen), 'цены OHLC совпали полностью': same_p, 'оборот: медиана |разницы|, %': round(statistics.median(A), 5) if A else None, 'макс, %': round(max(A), 4) if A else None,
            'окон с разницей оборота > 0,01 % или цены': len(bad), 'примеры': sorted(bad, key=lambda x: -abs(x[3]))[:5],
            'суточный оборот: сверено': cross[0], 'медиана |разницы|, %': round(statistics.median(dt), 4) if dt else None, '95-й процентиль, %': round(sorted(dt)[int(.95 * len(dt))], 3) if dt else None, 'макс суток, %': round(max(dt), 3) if dt else None, 'сменили сторону порога 10 млн': cross[1]}

def main():
    k = sys.argv.index('--'); recs = read(sys.argv[2:k]); src = pathlib.Path(sys.argv[k + 1])
    if sys.argv[1] == 'hourly': res = hourly(recs, json.loads(src.read_text('utf8'))['res'])
    else:
        arch = {}; start = (recs[0]['T'] // 86_400_000 - 1) * 86_400_000; count = ((recs[-1]['T'] - start) // 86_400_000 + 1) * sel.N
        for s in {w[0] for r in recs for w in r['rows']}:
            q = [x for f in sorted(src.glob(f'{s}-5m-*.zip')) for x in sel.read_zip(f.read_bytes()) if start <= x[0] < start + count * sel.STEP]
            if q: arch[s] = (start, sel.series(q, start, count))
        res = pair_blocks(recs, arch); res['diff'] = {'строк': len(res['diff']), 'примеры': res['diff'][:10]}
    print(json.dumps({'расчётов': len(recs), 'границ': len({r['T'] for r in recs}), **res}, ensure_ascii=False, indent=1))

if __name__ == '__main__': main()
