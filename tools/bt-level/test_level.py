"""Тесты BT-LEVEL-01: python -B test_level.py. Сети нет. Данные искусственные, плюс sample/ с BTC M5."""
import random, unittest
from dataclasses import replace
from pathlib import Path

import level as L

T0 = 1_735_689_600_000          # 2025-01-01T00:00Z
HERE = Path(__file__).resolve().parent


def flat(n15, price=100.0):
    """n15 спокойных M15: диапазон каждой ровно 1, значит ATR = 1."""
    return [L.Bar(T0 + i * L.M5, price, price + .5, price - .5, price, 10.0) for i in range(n15 * 3)]


def put(bars, i, **kw):
    bars[i] = replace(bars[i], **kw)


def peak(bars, j, high):
    """Вершина M15 номер j: средняя M5 получает максимум high, закрытия не меняются."""
    put(bars, j * 3 + 1, h=high)


def close_up(bars, i, c):
    put(bars, i, c=c, h=max(bars[i].h, c))


def walk(n, seed, price=1000.0):
    rnd, out = random.Random(seed), []
    for i in range(n):
        o = price
        c = o + rnd.gauss(0, 1.5)
        out.append(L.Bar(T0 + i * L.M5, o, max(o, c) + rnd.random(), min(o, c) - rnd.random(), c, rnd.random() * 9 + 1))
        price = c + rnd.gauss(0, .1)
        out[-1] = replace(out[-1], h=max(out[-1].h, o, c), l=min(out[-1].l, o, c))
    return out


def closes15(j):
    return T0 + (j + 1) * L.M15


def two_peaks(first=20, second=24, high=102.0, total=140):
    b = flat(total)
    peak(b, first, high)
    peak(b, second, high)
    return b


def none(_):
    return None


class Data(unittest.TestCase):
    def test_bad_rows(self):
        g = flat(3)
        L.check(g, L.M5)
        bad = {'разрыв': g[:3] + g[4:], 'дубль': g[:3] + [g[2]] + g[3:], 'порядок': [g[1], g[0]] + g[2:],
               'пусто': [], 'нуль': [replace(g[0], l=0.0)] + g[1:], 'объём': [replace(g[0], v=-1.0)] + g[1:],
               'nan': [replace(g[0], c=float('nan'))] + g[1:], 'inf': [replace(g[0], h=float('inf'))] + g[1:],
               'диапазон': [replace(g[0], h=99.9)] + g[1:], 'граница': [replace(x, t=x.t + 1) for x in g]}
        for name, rows in bad.items():
            with self.subTest(name), self.assertRaises(L.DataError):
                L.check(rows, L.M5)

    def test_m15_and_atr(self):
        g = [L.Bar(T0 + (i + 1) * L.M5, 10, 11 + i, 9 - i / 10, 10 + i / 10, 1.0) for i in range(6)]
        m = L.to_m15(g)                       # первые две M5 не образуют полной M15
        self.assertEqual([(x.t, x.o, x.h, x.l, x.c, x.v) for x in m], [(T0 + L.M15, 10, 15, 8.6, 10.4, 3.0)])
        bars = [L.Bar(i, 10, 11, 9, 10) for i in range(14)] + [L.Bar(14, 10, 20, 10, 19), L.Bar(15, 30, 31, 30, 30)]
        a = L.atr14(bars)
        self.assertEqual(a[:13], [None] * 13)
        self.assertEqual(a[13], 2)
        self.assertAlmostEqual(a[14], (2 * 13 + 10) / 14)
        self.assertAlmostEqual(a[15], (a[14] * 13 + 12) / 14)      # гэп: |H − предыдущее C|


class Levels(unittest.TestCase):
    def one(self, bars, n=1):
        s = L.scan(bars).signals
        self.assertEqual(len(s), n)
        return s[0] if s else None

    def test_long_exact(self):
        b = two_peaks()
        k = 27 * 3 + 5
        close_up(b, k, 102.5)
        s = self.one(b)
        a = (((13 + 2.5) / 14 * 13 + 1) / 14 * 13 + 1) / 14        # пик, затем две обычные свечи
        z = s.zone
        self.assertEqual((s.k, s.t), (k, b[k].t + L.M5))
        self.assertEqual((z.p_known, z.active_at, z.touches), (closes15(22), closes15(26), 2))
        self.assertAlmostEqual(z.a, a)
        self.assertAlmostEqual(z.hi, 102 + .2 * a)
        self.assertAlmostEqual(z.lo, 102 - .2 * a)

    def test_strict_close_and_first_only(self):
        b = two_peaks()
        hi = 102 + .2 * (((13 + 2.5) / 14 * 13 + 1) / 14 * 13 + 1) / 14
        z = L.scan(b[:27 * 3] + b[27 * 3:]).signals
        self.assertEqual(z, [])
        close_up(b, 90, hi)
        # равенство берём из самого движка, чтобы не зависеть от последнего знака
        probe = list(b)
        close_up(probe, 100, 110.0)
        exact = L.scan(probe).signals[-1].zone.hi
        b = two_peaks()
        close_up(b, 90, exact)
        self.one(b, 0)
        close_up(b, 91, exact + .01)
        close_up(b, 95, exact + 5)
        self.assertEqual(self.one(b).k, 91)

    def test_strict_pivot(self):
        b = two_peaks()
        peak(b, 26, 102.0)                    # сосед через одну равен вершине 24 — вершин там нет
        close_up(b, 100, 110)
        self.one(b, 0)

    def test_break_before_activation_kills(self):
        b = two_peaks()
        close_up(b, 23 * 3, 103)              # закрытие выше зоны между вершинами
        close_up(b, 100, 110)
        self.assertFalse([s for s in L.scan(b).signals if s.zone.p_open == closes15(19)])

    def test_pair_distance(self):
        for gap, ok in ((3, False), (4, True), (96, True), (97, False)):
            with self.subTest(gap):
                b = two_peaks(second=20 + gap, total=230)
                close_up(b, (20 + gap + 4) * 3, 110)
                self.one(b, int(ok))

    def test_zone_life(self):
        life = L.ZONE_LIFE // L.M5
        act = 27 * 3                          # активация на открытии этой M5
        for i, ok in ((act + life - 1, True), (act + life, False)):
            with self.subTest(i):
                b = two_peaks(total=160)
                close_up(b, i, 110)
                self.one(b, int(ok))

    def test_touch_does_not_extend_or_duplicate(self):
        b = two_peaks(total=160)
        peak(b, 30, 102.1)
        self.one(b, 0)
        c = list(b)
        close_up(c, 27 * 3 + L.ZONE_LIFE // L.M5, 110)
        self.one(c, 0)
        close_up(b, 120, 110)
        self.assertEqual(self.one(b).zone.touches, 3)

    def test_touch_is_not_a_new_first_peak(self):
        """Касание активной зоны не начинает новую пару, даже когда зона истекла."""
        b = two_peaks(total=160)
        peak(b, 30, 102.1)                    # касание
        peak(b, 125, 102.1)                   # зона уже истекла, до касания меньше 24 ч
        close_up(b, 135 * 3, 110)
        self.one(b, 0)

    def test_overlap_keeps_active(self):
        b = flat(140)
        peak(b, 20, 102.0)
        peak(b, 24, 101.6)                    # ниже зоны первой, но их зоны пересекаются
        peak(b, 28, 102.0)                    # активирует первую
        peak(b, 32, 101.5)                    # подходит второй, но та пересекает активную
        close_up(b, 120, 110)
        sc = L.scan(b)
        self.assertEqual([s.zone.price for s in sc.signals], [102.0])
        self.assertEqual(sc.counts['overlap_rejected'], 1)

    def test_simultaneous_prefers_earlier_first(self):
        b = flat(140)
        peak(b, 20, 102.0)
        peak(b, 24, 102.3)                    # вне зоны первой (0,2 ATR), зоны пересекаются
        peak(b, 28, 102.15)                   # внутри обеих
        close_up(b, 120, 110)
        sc = L.scan(b)
        self.assertEqual([(s.zone.price, s.zone.p_open) for s in sc.signals], [(102.0, closes15(19))])
        self.assertEqual(sc.counts['overlap_rejected'], 1)

    def test_linked_events(self):
        def level(b, j, price):
            peak(b, j, price)
            peak(b, j + 4, price)
        for shift, free in ((71, False), (72, True)):
            with self.subTest(shift):
                b = flat(200)
                level(b, 20, 102.0)
                level(b, 30, 105.0)
                close_up(b, 120, 103)
                close_up(b, 120 + shift, 110)
                s = L.scan(b).signals
                self.assertEqual([x.independent for x in s], [True, free])
                self.assertEqual(s[1].parent, s[1].t if free else s[0].t)
        b = flat(200)
        level(b, 20, 102.0)
        level(b, 30, 105.0)
        close_up(b, 130, 110)                 # одна свеча пробила оба уровня
        self.assertEqual([(x.zone.price, x.independent) for x in L.scan(b).signals], [(102.0, True), (105.0, False)])

    def test_mirror_reflection(self):
        """Отражение цен вокруг константы меняет местами лонг и шорт. Движок сам так не считает."""
        total = 0
        for seed in range(4):
            up = walk(3000, seed)
            down = [L.Bar(b.t, 3000 - b.o, 3000 - b.l, 3000 - b.h, 3000 - b.c, b.v) for b in up]
            x, y = L.scan(up).signals, L.scan(L.mirror(down)).signals
            self.assertEqual([(s.t, s.independent, s.zone.p_open, s.zone.q_open) for s in x],
                             [(s.t, s.independent, s.zone.p_open, s.zone.q_open) for s in y])
            for s, r in zip(x, y):
                self.assertAlmostEqual(s.zone.hi, 3000 + r.zone.hi, places=6)
            total += len(x)
        self.assertGreater(total, 20)


class NoFuture(unittest.TestCase):
    def test_prefix_and_changed_future(self):
        b = walk(4200, 7)
        full = L.scan(b).signals
        self.assertGreater(len(full), 5)
        view = lambda sig: [(s.t, s.independent, s.zone.p_open, s.zone.q_open, s.zone.lo, s.zone.hi) for s in sig]
        for cut in range(600, 4200, 450):
            T = b[cut].t
            past = [v for v in view(full) if v[0] <= T]
            self.assertEqual(view(L.scan(b[:cut]).signals), past)
            other = b[:cut] + [replace(x, o=x.o * 2, h=x.h * 2, l=x.l * 2, c=x.c * 2) for x in b[cut:]]
            self.assertEqual([v for v in view(L.scan(other).signals) if v[0] <= T], past)
            self.assertEqual(L.features(other)[:cut], L.features(b)[:cut])

    def test_control_ignores_future_and_breaks_after_it(self):
        b = walk(16 * 288, 3)
        sc = L.scan(b).signals
        feat = L.features(b)
        ev = [s.t for s in sc if s.independent]
        br = {s.t for s in sc}
        s = [x for x in sc if x.t > T0 + 14 * L.DAY and x.independent][0]
        full = L.pick_control(b, feat, s, br, ev)
        cut = s.k + 1
        ps = L.scan(b[:cut]).signals
        self.assertEqual(L.pick_control(b[:cut], L.features(b[:cut]), s, {x.t for x in ps},
                                        [x.t for x in ps if x.independent]), full)


class Control(unittest.TestCase):
    def setUp(self):
        self.b = flat(16 * 96)
        self.k = 15 * 288 + 13 * 12 + 4                         # 16 января, закрытие 13:25
        self.s = L.Signal(self.b[self.k].t + L.M5, self.k, None)
        self.f = L.features(self.b)

    def at(self, day, m5):                                       # момент закрытия
        return T0 + day * L.DAY + m5 * L.M5

    def pick(self, br=(), ev=()):
        return L.pick_control(self.b, self.f, self.s, set(br), list(ev))

    def test_tie_takes_last_same_hour(self):
        self.assertEqual(self.pick()[2], self.at(14, 13 * 12 + 11))

    def test_exclusions(self):
        last = self.at(14, 13 * 12 + 11)
        self.assertEqual(self.pick(br=[last])[2], last - L.M5)
        self.assertEqual(self.pick(ev=[last + L.M5])[2], last)               # пробой позже не мешает
        self.assertEqual(self.pick(ev=[last - L.EVENT_WINDOW])[2], last)     # окно уже закончилось
        known = self.pick(ev=[last - L.EVENT_WINDOW + L.M5])[2]              # окно ещё идёт
        self.assertEqual(known, self.at(13, 13 * 12 + 11))

    def test_nearest_and_14_days(self):
        f = list(self.f)
        f[self.k] = (.5, .1, .1)
        mark = lambda day, m: (day * 288 + m - 1)
        f[mark(1, 13 * 12)] = (.5, .1, .1)                       # ровно 14 дней назад — допустимо
        f[mark(0, 13 * 12)] = (.5, .1, .1)                       # 15 дней — нет
        f[mark(9, 14 * 12)] = (.5, .1, .1)                       # другой час — нет
        self.assertEqual(L.pick_control(self.b, f, self.s, set(), [])[2], self.at(1, 13 * 12))
        f[mark(1, 13 * 12)] = self.f[self.k]                     # остались только недопустимые двойники
        self.assertEqual(L.pick_control(self.b, f, self.s, set(), [])[2], self.at(14, 13 * 12 + 11))

    def test_no_pair(self):
        every = [self.at(d, m) for d in range(16) for m in range(1, 289)]
        self.assertIsNone(self.pick(br=every))


class Entries(unittest.TestCase):
    def go(self, *changes, k=10, lo=99.0, hi=101.0):
        b = [L.Bar(T0 + i * L.M5, 103., 103.5, 102.5, 103.) for i in range(120)]
        for i, kw in changes:
            put(b, k + i, **kw)
        return L.entry_b(b, k, lo, hi)

    def test_retest(self):
        ret = dict(l=100.5)
        wait, cancel = dict(l=100, c=100.5, h=103.5), dict(l=98, c=98.9)
        self.assertEqual(self.go((1, ret)), (12, 'вход'))
        self.assertEqual(self.go((12, ret)), (23, 'вход'))
        self.assertEqual(self.go((13, ret)), (None, 'нет ретеста'))
        self.assertEqual(self.go((0, ret)), (None, 'нет ретеста'))            # сама сигнальная не считается
        self.assertEqual(self.go((3, dict(l=101.0))), (14, 'вход'))           # касание края зоны
        self.assertEqual(self.go((3, dict(l=101.01))), (None, 'нет ретеста'))
        self.assertEqual(self.go((2, wait), (5, ret)), (16, 'вход'))          # закрытие в зоне не отменяет
        self.assertEqual(self.go((2, dict(l=99, c=99.0))), (None, 'нет ретеста'))
        self.assertEqual(self.go((2, dict(l=100, c=101.0))), (None, 'нет ретеста'))
        self.assertEqual(self.go((2, cancel), (5, ret)), (None, 'отмена: закрытие за зоной'))
        self.assertEqual(self.go((2, ret), (3, cancel)), (13, 'вход'))        # отмена после входа не важна

    def test_a_is_next_open_and_invalid(self):
        b = [L.Bar(T0 + i * L.M5, 103., 103.5, 102.5, 103.) for i in range(120)]
        put(b, 11, o=98.0, l=97.0)
        r = L.outcomes(b, 10, 99.0, 101.0, 10.0, none)            # стоп 98,0 — открытие ровно на нём
        self.assertEqual(r['A', '3pct'], (None, 'вход недействителен'))


class Exits(unittest.TestCase):
    def sim(self, *changes, stop=99.0, kind='2R', minutes=none, n=80):
        b = [L.Bar(T0 + i * L.M5, 100., 100.5, 99.5, 100.) for i in range(n)]
        for i, kw in changes:
            put(b, i, **kw)
        self.b = b
        return L.simulate(b, 1, stop, kind, minutes)

    def test_stop_target_time(self):
        t = self.sim((5, dict(l=99.0)))
        self.assertEqual((t.reason, t.exit, t.exit_t), ('стоп', 99.0, self.b[5].t))
        cost = .0007 * 199
        self.assertAlmostEqual(t.pct, -1 - cost)
        self.assertAlmostEqual(t.r, -1 - cost)
        self.assertAlmostEqual(t.cost_r, cost)
        t = self.sim((1, dict(h=102.0)))                          # свеча входа тоже проверяется
        self.assertEqual((t.reason, t.exit, t.target), ('цель', 102.0, 102.0))
        t = self.sim((9, dict(h=102.99)), (30, dict(h=103.0)), kind='3pct')
        self.assertEqual((t.reason, t.exit, t.exit_t), ('цель', 103.0, self.b[30].t))
        t = self.sim((72, dict(c=100.4)), (73, dict(l=90)))
        self.assertEqual((t.reason, t.exit, t.exit_t), ('срок', 100.4, self.b[1].t + 72 * L.M5))
        self.assertEqual(self.sim((72, dict(l=98))).reason, 'стоп')

    def test_gaps(self):
        t = self.sim((4, dict(o=97., l=96.)))
        self.assertEqual((t.reason, t.exit), ('стоп', 97.0))
        t = self.sim((4, dict(o=105., h=106., l=98.)))            # открытие за целью раньше касания стопа
        self.assertEqual((t.reason, t.exit), ('цель', 102.0))

    def test_both_touched(self):
        wide = (6, dict(h=103., l=98.))
        T = T0 + 6 * L.M5
        def minutes(*rows):
            return lambda t: [L.Bar(t + i * L.M1, *r) for i, r in enumerate(rows)]
        calm, up, down = (100, 100.5, 99.5, 100), (100, 103, 99.5, 100), (100, 100.5, 98, 100)
        t = self.sim(wide, minutes=minutes(calm, up, down, calm, calm))
        self.assertEqual((t.reason, t.exit, t.exit_t, t.flag), ('цель', 102.0, T + L.M1, 'm1'))
        t = self.sim(wide, minutes=minutes(calm, calm, down, up, calm))
        self.assertEqual((t.reason, t.exit, t.exit_t, t.flag), ('стоп', 99.0, T + 2 * L.M1, 'm1'))
        t = self.sim(wide, minutes=minutes(calm, (100, 103, 98, 100), up, calm, calm))
        self.assertEqual((t.reason, t.exit, t.flag), ('стоп', 99.0, 'm1_неясно'))
        t = self.sim(wide, minutes=minutes(calm, (98.5, 103, 98, 100), up, calm, calm))
        self.assertEqual((t.reason, t.exit, t.flag), ('стоп', 98.5, 'm1'))      # гэп минуты
        for m in (none, minutes(calm, up), minutes(*[calm] * 5)):
            t = self.sim(wide, minutes=m)
            self.assertEqual((t.reason, t.exit, t.flag), ('стоп', 99.0, 'm1_нет'))

    def test_short_is_mirror(self):
        b = [L.Bar(T0 + i * L.M5, 100., 100.5, 99.5, 100.) for i in range(80)]
        put(b, 7, l=97.0)
        t = L.simulate(L.mirror(b), 1, -101.0, '3pct', none)
        self.assertEqual((t.reason, -t.exit, -t.target), ('цель', 97.0, 97.0))
        self.assertAlmostEqual(t.pct, 3 - .0007 * 197)

    def test_short_history_is_error(self):
        with self.assertRaises(L.DataError):
            self.sim(n=72)


class Summary(unittest.TestCase):
    def test_median_of_even_and_odd(self):
        """При чётном числе сделок медиана — среднее двух средних, порядок строк не важен."""
        import run
        def rows(risks):
            return [dict(id=str(n), symbol='BTCUSDT', side='long', day='2025-01-17', role='signal', entry=e,
                         exit=x, paired=0, traded=1, pct='1', r='1', cost_r='0.1', risk_pct=str(v), flag='',
                         reason='срок') for n, v in enumerate(risks) for e, x in run.VARIANTS]
        for risks, want in (([4, 1, 3, 2], 2.5), ([9, 1], 5.0), ([5, 1, 3], 3.0), ([7], 7.0)):
            with self.subTest(risks):
                line = run.summarise(rows(risks))[0]
                self.assertEqual((line['trades'], float(line['risk_pct_median'])), (len(risks), want))


class RealSample(unittest.TestCase):
    """Каждый сигнал BTC перепроверяется по исходным свечам прямыми условиями протокола."""

    def test_signals_against_raw(self):
        import run
        m5, _ = run.load(HERE / 'sample' / 'BTCUSDT-5m-2025-01.zip', L.M5)
        for d in (1, -1):
            px = {b.t: (d * (b.h if d > 0 else b.l), d * b.c) for b in m5}       # (край, закрытие)
            top = lambda t: max(px[t + i * L.M5][0] for i in range(3))
            sig = L.scan(m5 if d > 0 else L.mirror(m5)).signals
            self.assertGreater(len(sig), 20)
            last = None
            for s in sig:
                z = s.zone
                for p in (z.p_open, z.q_open):
                    self.assertTrue(all(top(p) > top(p + x * L.M15) for x in (-2, -1, 1, 2)))
                self.assertEqual((z.p_known, z.active_at), (z.p_open + 3 * L.M15, z.q_open + 3 * L.M15))
                self.assertEqual(top(z.p_open), z.price)
                self.assertTrue(z.lo <= top(z.q_open) <= z.hi)
                self.assertTrue(L.H1 <= z.q_open - z.p_open <= L.DAY)
                self.assertTrue(z.active_at < s.t <= z.active_at + L.DAY)
                between = [px[t][1] for t in range(z.p_open, s.t - L.M5, L.M5)]
                self.assertTrue(max(between) <= z.hi < px[s.t - L.M5][1])
                self.assertEqual(s.independent, last is None or s.t >= last + 6 * L.H1)
                if s.independent:
                    last = s.t


if __name__ == '__main__':
    unittest.main(verbosity=1)
