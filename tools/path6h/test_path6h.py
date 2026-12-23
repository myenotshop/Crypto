"""Тесты SCR-005 на искусственных свечах. Сети и рыночных данных нет.

python3 -m unittest -v      из папки tools/path6h
"""
from collections import Counter
import contextlib
import datetime as dt
from fractions import Fraction as F
import functools
import hashlib
import io
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock
import urllib.parse
import zipfile

import check2
import loader
import path6h as p
import run
from path6h import DAY, M5, MIN

D = dt.date
T0 = loader.day_ms(D(2025, 10, 2))
STOP, FEE = F(1), F('0.04')
CORE_COMMIT = '3fbe3683ca082d4ce412c071c60bc7bda5f1cf10'
CORE_BLOB = 'aea46db3c5c786591b4db118ecc34a42cea9a3a7'


def flat(before=1440, after=361, T=T0, price='100', quote='10000'):
    return {t: (price, price, price, price, quote) for t in range(T - before * MIN, T + after * MIN, MIN)}


def setup(q5='100000', base='50000', high='100.5', low='99.5', day='10000000', T=T0):
    """Сутки с заданными точными значениями: оборот M5, медиана 12 блоков, размах, оборот 24 ч."""
    rows = flat(T=T, quote='0')
    for k in range(2, 14):
        rows[T - k * M5] = ('100', '100', '100', '100', base)
    rows[T - M5] = ('100', high, low, '100', q5)
    rest = F(day) - F(q5) - 12 * F(base)
    rows[T - DAY] = ('100', '100', '100', '100', dec_str(rest))
    return rows


def dec_str(x):
    n = x * 10 ** 18
    assert n.denominator == 1 and n >= 0
    s = str(n.numerator).rjust(19, '0')
    return f'{s[:-18]}.{s[-18:]}'


def bars(rows):
    return p.Bars({t: p.minute(*r) for t, r in rows.items()})


def status(rows, T=T0):
    first = p.status_at(bars(rows), T)[0]
    second = check2.labels({t: check2.parse(r) for t, r in rows.items()}, T, T + M5)[T][0]
    assert first == second, (first, second)
    return first


def way(rows, T=T0, stop=STOP, fee=FEE):
    """Путь по обоим расчётам; возвращает первый, убедившись, что второй равен ему."""
    a = p.outcome(bars(rows), T, stop, fee)
    b = check2.path_of({t: check2.parse(r) for t, r in rows.items()}, T, stop, fee)
    if a is None or b is None:
        assert a is b
        return None
    for k in ('long', 'short'):
        b[k] = dict(zip(('first', 'minute', 'net', 'worst'), b[k]))
    assert a == b, (a, b)
    return a


def bar(rows, k, o='100', h='100', l='100', c='100'):
    """Изменить k-ю минуту пути (1–360)."""
    rows[T0 + k * MIN] = (o, h, l, c, '10000')
    return rows


class Selection(unittest.TestCase):
    def test_exact_thresholds(self):
        cases = [({}, 'active'),
                 (dict(high='100.499999999999999999'), 'narrow_range'),
                 (dict(base='50000.000000000001'), 'normal_volume'),
                 (dict(base='50000.000000000001', high='100', low='100'), 'normal_volume'),
                 (dict(q5='99999.999999999999', base='100'), 'low_5m'),
                 (dict(day='9999999.999999999999'), 'low_24h'),
                 (dict(base='0'), 'invalid')]
        for change, want in cases:
            with self.subTest(change):
                self.assertEqual(status(setup(**change)), want)

    def test_median_is_mean_of_two_middle_blocks(self):
        rows = setup()
        for k in range(2, 14):
            rows[T0 - k * M5] = ('100',) * 4 + ('30000' if k < 8 else '70000',)
        self.assertEqual(status(rows), 'active')

    def test_missing_and_bad_minutes(self):
        for back, value, want in [(1, 'gap', 'gap'), (65, 'gap', 'gap'), (66, 'gap', 'unknown_24h'),
                                  (1440, 'gap', 'unknown_24h'), (3, '-1', 'invalid'), (66, '-1', 'unknown_24h')]:
            rows = setup()
            if value == 'gap':
                del rows[T0 - back * MIN]
            else:
                rows[T0 - back * MIN] = ('100',) * 4 + (value,)
            with self.subTest(back=back, value=value):
                self.assertEqual(status(rows), want)

    def test_minute_1441_is_not_used(self):
        rows = setup(day='9999999')
        rows[T0 - 1441 * MIN] = ('100',) * 4 + ('5000000',)
        self.assertEqual(status(rows), 'low_24h')

    def test_minute_T_is_future(self):
        rows = setup()
        want = p.status_at(bars(rows), T0)
        for t in range(T0, T0 + 361 * MIN, MIN):
            rows[t] = ('1', '900', '0.5', '700', '99999999')
        self.assertEqual(p.status_at(bars(rows), T0), want)
        for t in range(T0, T0 + 361 * MIN, MIN):
            del rows[t]
        self.assertEqual(p.status_at(bars(rows), T0), want)

    def test_repeat_after_exactly_six_hours(self):
        H = 60 * MIN
        got = p.without_repeats([(0, 'narrow_range'), (H, 'active'), (6 * H - M5, 'active'),
                                 (6 * H, 'active'), (12 * H - M5, 'narrow_range'), (12 * H, 'narrow_range')])
        self.assertEqual([t for t, _ in got], [0, 6 * H, 12 * H])

    def test_controls_limit_order_and_tolerance(self):
        def r(x):
            return p.dec(x), p.dec('100')
        pool = [('E', r('0.6')), ('OUT', r('0.600000000000000001')), ('B', r('0.52')), ('A', r('0.48')),
                ('C', r('0.5')), ('D', r('0.45')), ('F', r('0.4'))]
        self.assertEqual(p.pick_controls('narrow_range', r('0.5'), pool), ['C', 'A', 'B', 'D', 'E'])
        self.assertEqual(p.pick_controls('narrow_range', r('0.9'), pool), [])
        self.assertEqual(p.pick_controls('active', r('5'), pool)[:2], ['OUT', 'E'])

    def test_extra_digits_are_not_rounded(self):
        with self.assertRaises(ValueError):
            p.dec('1.0000000000000000001')


class Outcome(unittest.TestCase):
    def test_exactly_three_percent(self):
        r = way(bar(flat(), 7, h='103'))
        self.assertEqual((r['up3'], r['down3'], r['up'], r['up_minute'], r['touched']), (7, None, 3, 7, True))
        self.assertEqual(r['long']['first'], 'target')
        self.assertEqual(r['long']['net'], 3 - F('0.04') * (1 + F('1.03')))
        self.assertEqual(r['short']['first'], 'stop')
        r = way(bar(flat(), 7, h='102.999999999999'))
        self.assertEqual((r['up3'], r['touched'], r['long']['first']), (None, False, 'none'))
        self.assertEqual(way(bar(flat(), 9, l='97'))['short']['first'], 'target')

    def test_target_and_stop_in_one_minute(self):
        r = way(bar(flat(), 5, h='103', l='99'))
        self.assertEqual((r['long']['first'], r['long']['net']), ('unclear', None))
        self.assertEqual(r['long']['worst'], -1 - F('0.04') * F('1.99'))
        r = way(bar(flat(), 5, h='101', l='97'))
        self.assertEqual((r['short']['first'], r['short']['net']), ('unclear', None))

    def test_order_and_gap_through_stop(self):
        self.assertEqual(way(bar(bar(flat(), 5, l='99'), 6, h='103'))['long']['first'], 'stop')
        self.assertEqual(way(bar(bar(flat(), 5, h='103'), 6, l='99'))['long']['first'], 'target')
        r = way(bar(flat(), 5, o='98', h='98', l='98', c='98'))
        self.assertEqual(r['long']['net'], -2 - F('0.04') * F('1.98'))
        r = way(bar(flat(), 5, o='102', h='102', l='102', c='102'))
        self.assertEqual(r['short']['net'], -2 - F('0.04') * F('2.02'))

    def test_no_level_exits_at_last_close(self):
        r = way(bar(flat(), 360, h='100.5', c='100.5'))
        self.assertEqual(r['long']['net'], F('0.5') - F('0.04') * F('2.005'))
        self.assertEqual(r['short']['net'], -F('0.5') - F('0.04') * F('2.005'))

    def test_window_is_minutes_1_to_360(self):
        self.assertFalse(way(bar(flat(after=370), 0, h='150', l='50'))['touched'])
        self.assertFalse(way(bar(flat(after=370), 361, h='150', l='50'))['touched'])
        self.assertEqual(way(bar(flat(), 360, h='103'))['up3'], 360)
        self.assertEqual(way(bar(flat(), 1, h='103'))['up3'], 1)

    def test_incomplete_window_is_unknown_even_after_touch(self):
        self.assertIsNotNone(way(flat(after=361)))
        self.assertIsNone(way(bar(flat(after=360), 1, h='103')))
        for k in (1, 200, 360):
            rows = bar(flat(), 1, h='103')
            del rows[T0 + k * MIN]
            self.assertIsNone(way(rows))
        self.assertIsNone(way(bar(flat(), 200, h='99')))
        rows = flat()
        del rows[T0]                       # минута задержки в окно не входит
        self.assertIsNotNone(way(rows))


class Moves(unittest.TestCase):
    def both(self, rows, a=T0, b=T0 + 700 * MIN):
        first = p.find_moves(bars(rows), a, b)
        self.assertEqual(first, check2.moves_of({t: check2.parse(r) for t, r in rows.items()}, a, b))
        return [((s - T0) // MIN, (m - T0) // MIN, w) for s, m, w in first]

    def test_move_rules(self):
        self.assertEqual(self.both(bar(flat(after=700), 50, h='103')), [(49, 50, 'up')])
        self.assertEqual(self.both(bar(flat(after=700), 50, h='102.999')), [])
        self.assertEqual(self.both(bar(flat(after=700), 50, l='97')), [(49, 50, 'down')])
        self.assertEqual(self.both(bar(flat(after=700), 50, h='103', l='97')), [(49, 50, 'unclear')])
        rows = bar(flat(after=700), 50, h='103')
        del rows[T0 + 49 * MIN]
        self.assertEqual(self.both(rows), [])

    def test_move_window_is_360_minutes(self):
        self.assertEqual(self.both(bar(bar(flat(after=700), 10, l='98'), 370, h='101')), [(10, 370, 'up')])
        self.assertEqual(self.both(bar(bar(flat(after=700), 10, l='98'), 371, h='101')), [])

    def test_signal_before_during_none_unknown(self):
        b = bars(flat(before=3000, after=400))
        s, m = T0 + 100 * MIN, T0 + 130 * MIN
        blank = {T: 'low_5m' for T in range(T0 - 2 * DAY, T0 + DAY, M5)}

        def group(**marks):
            st = dict(blank)
            for k, v in marks.items():
                st[T0 + int(k[1:]) * MIN] = v
            return p.classify_move(b, st, s, m)
        self.assertEqual(group(), ('none', False))
        self.assertEqual(group(t40='narrow_range'), ('before', False))
        self.assertEqual(group(t100='active'), ('before', False))
        self.assertEqual(group(t35='active'), ('none', False))
        self.assertEqual(group(t125='active'), ('during', False))
        self.assertEqual(group(t130='active'), ('none', False))      # вход уже позже движения
        self.assertEqual(group(t70='gap'), ('unknown', False))
        early = {T: v for T, v in blank.items() if T >= T0}
        self.assertEqual(p.classify_move(b, early, s, m), ('none', None))

    def test_illiquid_moves_are_apart(self):
        b = bars(flat(before=1440, after=400, quote='1'))
        self.assertEqual(p.classify_move(b, {}, T0, T0 + MIN)[0], 'low_24h')


class Verdict(unittest.TestCase):
    def test_order_and_edges(self):
        v = p.verdict
        self.assertEqual(v(200, 200, 20, .05, .001, 5), 'успех, нужен второй период')
        self.assertEqual(v(200, 200, 20, .049, .001, 5), 'мало для практики')
        self.assertEqual(v(200, 200, 20, .3, 0, 5), 'преимущества не установлено')
        self.assertEqual(v(250, 200, 20, .05, .001, 5), 'успех, нужен второй период')
        for args in [(251, 200), (199, 199), (0, 0)]:
            self.assertEqual(v(*args, 20, .3, .1, 5), 'не решено')
        self.assertEqual(v(200, 200, 19, .3, .1, 5), 'не решено')

    def test_bootstrap_takes_whole_days(self):
        rows = [(d, F(d % 2)) for d in range(20) for _ in range(10)]
        mean, low, high, drop = p.bootstrap(rows)
        self.assertEqual(mean, .5)
        self.assertTrue(.2 <= low <= .35 and .65 <= high <= .8, (low, high))
        self.assertEqual(len(drop), 20)
        self.assertEqual(p.bootstrap([(1, F(1, 3)), (2, F(1, 3))])[1:3], (1 / 3, 1 / 3))
        self.assertEqual(p.bootstrap(rows)[:3], (mean, low, high))


def market(seed, coins=7, minutes=2 * 1440 + 361):
    """Случайный рынок: всплески оборота, пропуски, испорченные минуты, разные волатильности."""
    rnd, out = random.Random(seed), {}
    start = T0 - DAY
    for i in range(coins):
        price, rows, burst = 100.0, {}, 0
        vol = rnd.choice([.0004, .0008, .0015])
        level = 1500 if i == 0 else 20000
        for k in range(minutes):
            if rnd.random() < .006:
                burst = 5
            burst -= 1
            o = price
            price *= 1 + rnd.gauss(0, vol * (2 if burst > 0 else 1))
            h, l = max(o, price) * (1 + rnd.random() * vol), min(o, price) * (1 - rnd.random() * vol)
            q = level * rnd.uniform(.5, 1.5) * (4 if burst > 0 else 1)
            rows[start + k * MIN] = (f'{o:.5f}', f'{h + .00001:.5f}', f'{l - .00001:.5f}', f'{price:.5f}', f'{q:.4f}')
        if i == 1:
            del rows[start + 2500 * MIN]
        if i == 2:
            rows[start + 2700 * MIN] = ('1', '0', '2', '1', '5')
        out[f'C{i}USDT'] = rows
    return out


class Whole(unittest.TestCase):
    def run_both(self, data, start=T0, end=T0 + DAY):
        a = p.run(data, lambda s: bars(data[s]), start, end, STOP, FEE, 5)
        return a, check2.recompute(data, data.get, start, end, '1', '0.04')

    def test_two_calculations_agree(self):
        seen, groups = Counter(), Counter()
        for seed in range(6):
            a, b = self.run_both(market(seed))
            self.assertEqual(check2.compare(a, b), [])
            seen.update(a['counts'])
            groups.update(e['status'] for e in a['events'])
            seen['pairs'] += a['groups']['narrow_range']['pairs']
            seen['unknown'] += sum(g['path_unknown'] for g in a['groups'].values())
            seen['moves'] += len(a['moves'])
        # проверка не должна проходить на пустом наборе
        for k in ('gap', 'invalid', 'unknown_24h', 'low_24h', 'normal_volume', 'pairs', 'unknown', 'moves'):
            self.assertGreater(seen[k], 0, k)
        self.assertGreater(groups['active'], 0)
        self.assertGreater(groups['narrow_range'], 0)

    def test_compare_catches_a_change(self):
        a, b = self.run_both(market(1))
        e = next(e for e in a['events'] if e['path'])
        e['path']['up'] += F(1, 10 ** 9)
        self.assertEqual(len(check2.compare(a, b)), 1)

    def test_future_does_not_change_selection_or_controls(self):
        data = market(3)
        cut = T0 + DAY // 2
        rnd, changed = random.Random(9), {}
        for s, rows in data.items():
            changed[s] = {t: r for t, r in rows.items() if t < cut}
            for t in rows:
                if t >= cut and rnd.random() > .05:
                    changed[s][t] = ('50', '80', '20', '60', str(rnd.randrange(10 ** 6)))
        pick = [[(e['T'], e['symbol'], e['status'], e['controls'])
                 for e in self.run_both(d)[0]['events'] if e['T'] <= cut] for d in (data, changed)]
        self.assertGreater(len(pick[0]), 5)
        self.assertEqual(*pick)

    def test_unknown_control_is_not_replaced(self):
        data = {'AUSDT': setup(high='100.4')}
        for i in range(6):
            data[f'N{i}USDT'] = setup(base='60000', high='100.4')
        for i in range(2):
            del data[f'N{i}USDT'][T0 + 300 * MIN]
        bar(data['N2USDT'], 10, h='103')
        bar(data['N5USDT'], 10, h='103')
        a, b = self.run_both(data, T0, T0 + M5)
        self.assertEqual(check2.compare(a, b), [])
        e, = a['events']
        self.assertEqual(e['controls'], [f'N{i}USDT' for i in range(5)])
        self.assertEqual((e['controls_known'], e['diff'], e['quote']), (3, -F(1, 3), 'unknown'))

    def test_statuses_match_original_core(self):
        """Сверка с закреплённым scr-core.js; спред и свежесть подставлены только для сравнения порогов."""
        got = subprocess.run(['git', 'show', f'{CORE_COMMIT}:screener/scr-core.js'], capture_output=True)
        if got.returncode:
            local = Path(__file__).resolve().parents[2] / 'screener' / 'scr-core.js'
            if local.is_file():
                raw = local.read_bytes()
                if hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest() == CORE_BLOB:
                    got = subprocess.CompletedProcess(['local pinned blob'], 0, stdout=raw)
        if got.returncode or not shutil.which('node'):
            self.skipTest('нет node или коммита ' + CORE_COMMIT[:7])
        blob = b'blob %d\0' % len(got.stdout) + got.stdout
        self.assertEqual(hashlib.sha1(blob).hexdigest(), CORE_BLOB)
        cases, mine = [], []
        for rows in [*market(4).values(), setup(), setup(high='100.499999999999999999'),
                     setup(base='50000.000000000001'), setup(q5='99999.999999999999', base='100'),
                     setup(day='9999999.999999999999'), setup(base='0')]:
            b, last = bars(rows), max(rows)
            for T in range(T0, min(T0 + DAY, last), M5):
                state = p.status_at(b, T)[0]
                if state == 'unknown_24h':
                    continue
                day = F(b.turnover(T - DAY, T), p.UNIT)
                window = [[t, *rows[t]] for t in range(T - 65 * MIN, T, MIN) if t in rows]
                cases.append([T, dec_str(day), window])
                mine.append(state)
        script = '''
const S = require(process.argv[1]); let s = '';
process.stdin.on('data', d => s += d).on('end', () => console.log(JSON.stringify(JSON.parse(s).map(([T, day, w]) => {
  const cache = new Map(w.map(([t, open, high, low, close, quote]) => [t, {t, open, high, low, close, quote}]));
  return S.evaluate(S.caseFromMinutes({symbol: 'X', cache, T, turnover24: day, bid: '100', ask: '100',
    quoteTime: T, serverNow: T})).status;
}))));'''
        with tempfile.TemporaryDirectory() as tmp:
            core = tmp + '/scr-core.js'
            with open(core, 'wb') as f:
                f.write(got.stdout)
            res = subprocess.run(['node', '-e', script, core], input=json.dumps(cases).encode(),
                                 capture_output=True, check=True)
        self.assertEqual(json.loads(res.stdout), mine)
        self.assertTrue({'active', 'narrow_range', 'normal_volume', 'low_5m', 'low_24h', 'gap', 'invalid'} <= set(mine))


def archive(symbol, label, first, last, damage=None):
    name = f'{symbol}-1m-{label}'
    lines = ['open_time,open,high,low,close,volume,close_time,quote_volume,count,tbv,tbq,ignore']
    for t in range(loader.day_ms(first), loader.day_ms(last + loader.ONE), MIN):
        lines.append(f'{t},100,100,100,100,1,{t + MIN - 1},20000,1,1,1,0')
    if damage:
        lines = damage(lines)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(name + '.csv', '\n'.join(lines))
    blob = buf.getvalue()
    return blob, f'{hashlib.sha256(blob).hexdigest()}  {name}.zip\n'.encode()


class Loading(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.asked, self.web = [], {}

    def config(self, start='2025-10-05', end='2025-10-05', **change):
        a = dict(start=start, end=end, stop_pct='1', fee_pct_per_side='0.04', min_effect_pp=5,
                 by='тест', date='2026-01-01') | change
        f = self.dir / 'config.json'
        f.write_text(json.dumps(dict(approved=a)), encoding='utf-8')
        return f

    def get(self, url):
        self.asked.append(url)
        return self.web.get(url)

    def put(self, symbol, kind, label, first, last, **kw):
        url = loader.file_url(symbol, kind, label)
        self.web[url], self.web[url + '.CHECKSUM'] = archive(symbol, label, first, last, **kw)
        return url

    def make(self, **kw):
        return loader.Loader(self.dir / 'data', self.config(**kw), self.get)

    def test_nothing_without_approval(self):
        empty = self.dir / 'empty.json'
        empty.write_text('{"approved": null}')
        with self.assertRaises(loader.Refused):
            loader.Loader(self.dir, empty, self.get)
        with self.assertRaises(loader.Refused):
            self.make(by='')
        self.assertEqual(self.asked, [])

    def test_reserve_is_refused_by_whole_file(self):
        for a, b in [((2026, 7, 1), (2026, 7, 1)), ((2026, 11, 9), (2026, 11, 9)), ((2026, 8, 1), (2026, 8, 2)),
                     ((2026, 6, 30), (2026, 6, 30)), ((2026, 11, 10), (2026, 11, 30)), ((2026, 1, 1), (2026, 12, 31))]:
            with self.subTest(a=a), self.assertRaises(loader.Refused):
                self.make(start=D(*a).isoformat(), end=D(*b).isoformat())
        self.assertEqual(self.asked, [])
        loader.guard_reserve(D(2026, 6, 1), D(2026, 6, 30))
        loader.guard_reserve(D(2026, 11, 10), D(2026, 11, 10))
        for span in [(D(2026, 7, 1),) * 2, (D(2026, 11, 9),) * 2, (D(2026, 6, 30), D(2026, 7, 1)), loader.month_span(D(2026, 11, 20))]:
            with self.assertRaises(loader.Refused):
                loader.guard_reserve(*span)
        self.assertEqual(loader.plan(D(2026, 6, 29), D(2026, 6, 29))[-1][1], '2026-06-30')

    def test_viewed_periods_are_refused(self):
        for a, b in [(D(2025, 5, 1), D(2025, 5, 2)), (D(2025, 2, 1), D(2025, 3, 1)), (D(2026, 12, 1), D(2026, 12, 5))]:
            with self.assertRaises(loader.Refused):
                loader.plan(a, b)
        loader.plan(D(2025, 7, 1), D(2025, 7, 1))      # прогрев на просмотренном дне допустим

    def test_plan_has_warmup_and_tail(self):
        self.assertEqual([x[:2] for x in loader.plan(D(2025, 10, 1), D(2025, 10, 31))],
                         [('daily', '2025-09-30'), ('monthly', '2025-10'), ('daily', '2025-11-01')])

    def test_download_and_bars(self):
        for d in (4, 5, 6):
            self.put('AUSDT', 'daily', f'2025-10-0{d}', D(2025, 10, d), D(2025, 10, d))
        ld = self.make()
        self.assertEqual([v is not None for v in ld.download('AUSDT').values()], [True] * 3)
        a = loader.day_ms(D(2025, 10, 5))
        self.assertTrue(ld.bars('AUSDT').usable(a - DAY, a + 2 * DAY))
        asked = len(self.asked)
        ld.download('AUSDT')
        self.assertEqual(len(self.asked), asked)       # повтор берёт сохранённое
        self.assertEqual(set(ld.download('NOUSDT').values()), {None})

    def test_command_line_end_to_end(self):
        def spike(lines):
            """Всплеск оборота в 12:00–12:05 и ход +3 % через час."""
            for i, r in enumerate(lines):
                f = r.split(',')
                if 721 <= i <= 725:
                    f[7] = '90000'
                if i == 790:
                    f[2] = '103'
                lines[i] = ','.join(f)
            return lines
        for sym in ('AUSDT', 'BUSDT'):
            for d in (4, 5, 6):
                self.put(sym, 'daily', f'2025-10-0{d}', D(2025, 10, d), D(2025, 10, d),
                         damage=spike if (sym, d) == ('AUSDT', 5) else None)
        data = self.dir / 'data'
        data.mkdir()
        (data / 'symbols.json').write_text('["AUSDT", "BUSDT"]')
        ready = functools.partial(loader.Loader, config=self.config(), get=self.get)
        ready(data).freeze(['AUSDT','BUSDT'])
        out = io.StringIO()
        with mock.patch.object(loader, 'Loader', ready), contextlib.redirect_stdout(out):
            self.assertEqual(run.main(['download', str(data)]), 0)
            self.assertEqual(run.main(['calc', str(data)]), 0)
            result = json.loads((data / 'result.json').read_text(encoding='utf-8'))
            e, = result['events']
            self.assertEqual((e['symbol'], e['status'], e['controls'], e['diff']), ('AUSDT', 'narrow_range', ['BUSDT'], 1))
            self.assertEqual((e['T'] - loader.day_ms(D(2025, 10, 5))) // MIN, 725)
            self.assertEqual((result['mismatches'], result['groups']['narrow_range']['verdict']), (0, 'не решено'))
            (data / 'AUSDT-1m-2025-10-05.zip').write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'manifest'):
                run.main(['calc', str(data)])

    def test_bad_checksum_and_half_pair(self):
        urls = [self.put('AUSDT', 'daily', f'2025-10-0{d}', D(2025, 10, d), D(2025, 10, d)) for d in (4, 5, 6)]
        good = self.web[urls[0]]
        self.web[urls[0]] = good + b'x'
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            self.make().download('AUSDT')
        self.assertFalse((self.dir / 'data' / 'AUSDT-1m-2025-10-04.zip').exists())
        self.web[urls[0]] = good
        del self.web[urls[1] + '.CHECKSUM']
        with self.assertRaisesRegex(ValueError, 'половина'):
            self.make().download('AUSDT')

    def test_bad_times_are_refused(self):
        day = D(2025, 10, 5)
        damage = [lambda x: x + [x[-1]], lambda x: x[:1] + x[2:] + [x[1]],
                  lambda x: x[:1] + [r.replace(r.split(',')[0], r.split(',')[0] + '000', 1) for r in x[1:]]]
        for f in damage:
            blob, _ = archive('AUSDT', '2025-10-05', day, day, damage=f)
            with self.assertRaisesRegex(ValueError, 'время'):
                list(loader.read_zip(blob, 'AUSDT-1m-2025-10-05.csv', day, day))
        blob, _ = archive('AUSDT', '2025-10-05', day, day, damage=lambda x: x[:5] + x[6:])
        self.assertEqual(len(list(loader.read_zip(blob, 'AUSDT-1m-2025-10-05.csv', day, day))), 1439)

    def test_universe_from_previous_month(self):
        def page(names, more):
            body = ''.join(f'<CommonPrefixes><Prefix>{loader.ROOT}monthly/klines/{n}/</Prefix></CommonPrefixes>'
                           for n in names)
            return (f'<ListBucketResult xmlns="x"><Prefix>{loader.ROOT}monthly/klines/</Prefix>'
                    f'<IsTruncated>{str(bool(more)).lower()}</IsTruncated><NextMarker>{more}</NextMarker>{body}'
                    '</ListBucketResult>').encode()

        def get(url):
            self.asked.append(url)
            if url.startswith(loader.LISTING):
                marker = urllib.parse.parse_qs(url.split('?')[1]).get('marker')
                return page(['CUSDT', 'NEWUSDT'], '') if marker else page(['AUSDT', 'AUSDC', 'AUSDT_251226'], 'k')
            return b'x' if '2025-09.zip.CHECKSUM' in url and 'NEW' not in url else None
        ld = loader.Loader(self.dir / 'data', self.config(), get)
        self.assertEqual(ld.universe(), ['AUSDT', 'CUSDT'])
        asked = len(self.asked)
        self.assertEqual((ld.universe(), len(self.asked)), (['AUSDT', 'CUSDT'], asked))


if __name__ == '__main__':
    unittest.main()
