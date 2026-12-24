"""python3 -m unittest   из tools/impact. Один сохранённый снимок STRK и искусственные последовательности."""
from fractions import Fraction as F
import random
import unittest

import impact as m

X = m.load_example()
BIDS, ASKS = ([tuple(r) for r in X[s]] for s in ('bids', 'asks'))
BIG, SMALL = 8649022, 500000
BASE = dict(t0=0, deadline=60_000, latency=100, max_age=1000, taker_pct='0.04', maker_pct='0.04')


def every(step, end, book=lambda t: (BIDS, ASKS)):
    return [(t, *book(t)) for t in range(0, end + 1, step)]


def sim(frames, side='sell', qty=BIG, plan='whole', **kw):
    return m.simulate(frames, side, qty, plan, **{**BASE, 'pause': 10_000, **kw})


class Snapshot(unittest.TestCase):
    def test_task_numbers(self):
        m.check_book(BIDS, ASKS)
        for e in X['examples']:
            q = e['quantity_units']
            for side, rows in (('sell', BIDS), ('buy', ASKS)):
                want, got = e[m.BOOK[side]], m.walk(rows, q)
                money = sum(p * n for p, n in got)
                self.assertEqual(len(got), want['levels'])
                self.assertEqual(money, round(want['quote_usdt'] * 10 ** 6))
                self.assertEqual(m.loss(side, rows[0][0], got), round(want['cost_vs_best_usdt'] * 10 ** 6))
                self.assertAlmostEqual(money / q / 10 ** 5, want['vwap_usdt'], places=10)

    def test_burst_equals_one_order_in_every_mode(self):
        for side in ('sell', 'buy'):
            for q in (BIG, SMALL):
                for refill in m.REFILL:
                    a, b = (sim(every(1000, 60_000), side, q, p, refill=refill) for p in ('whole', 'burst'))
                    self.assertEqual([a[k] for k in ('loss', 'fee', 'open')], [b[k] for k in ('loss', 'fee', 'open')])

    def test_depth_edge_and_lower_bound(self):
        rows = [(1000, 1), (999, 2), (997, 4)]
        self.assertEqual(m.depth(rows, '0.1'), (1000 + 1998, True))
        self.assertEqual(m.depth(rows, '0.3'), (1000 + 1998 + 3988, True))
        self.assertEqual(m.depth(rows, '0.31'), (1000 + 1998 + 3988, False))

    def test_capacity_is_exact(self):
        rnd = random.Random(1)
        for _ in range(200):
            rows, p = [], 10_000
            for _ in range(6):
                rows.append((p, rnd.randint(1, 40)))
                p -= rnd.randint(1, 9)
            bps = F(rnd.randint(1, 200), 10)
            total = sum(q for _, q in rows)
            good = [q for q in range(1, total + 1)
                    if m.loss('sell', 10_000, m.walk(rows, q)) <= bps * q]
            self.assertEqual(m.capacity(rows, bps), (max(good), max(good) < total))

    def test_capacity_exactly_at_limit(self):
        self.assertEqual(m.capacity([(1000, 1), (999, 1)], 5), (2, False))

    def test_no_book_beyond_last_price(self):
        r = sim([(0, [(100, 5), (99, 5)], [(101, 5)])], qty=12, deadline=500)
        self.assertEqual((r['status'], r['filled'], r['open']), ('остаток не закрыт', 10, 2))


class UsedLiquidity(unittest.TestCase):
    def book(self, q100, q99=50):
        return ([(100, q100), (99, q99)] if q100 else [(99, q99)]), [(101, 9)]

    def test_static_book_gives_no_gain_from_waiting(self):
        for refill in ('none', 'observed'):
            a, b = (sim(every(1000, 60_000), plan=p, refill=refill) for p in ('whole', 'twap'))
            self.assertEqual(a['loss'], b['loss'])
        self.assertLess(sim(every(1000, 60_000), plan='twap', refill='full')['loss'], a['loss'])

    def test_modes_after_drop_and_return(self):
        # Видно 10, забрали 10; уровень исчез, затем снова 10; затем вырос до 14.
        for refill, want in (('none', [0, 0, 0]), ('observed', [0, 10, 14]), ('full', [None, 10, 14])):
            led = m.Ledger('sell', refill)
            led.observe(self.book(10)[0])
            self.assertEqual(led.take(10), [(100, 10)])
            got = []
            for q in (0, 10, 14):
                led.observe(self.book(q)[0])
                got.append(dict(led.available()).get(100, None if refill == 'full' else 0))
            self.assertEqual(got, want)

    def test_partial_use_and_decrease(self):
        led = m.Ledger('sell', 'observed')
        led.observe(self.book(10)[0])
        led.take(4)
        for q, want in ((7, 3), (9, 5), (2, 0), (3, 1)):
            led.observe(self.book(q)[0])
            self.assertEqual(dict(led.available())[100], want)

    def test_gap_and_window_edge_do_not_refill(self):
        for hidden in (None, [(103, 1), (102, 1)]):
            led = m.Ledger('sell', 'observed')
            led.observe([(101, 1), (100, 10)])
            led.take(9)
            led.observe(hidden)
            led.observe([(101, 1), (100, 30)])
            self.assertEqual(dict(led.available())[100], 2)

    def test_buy_side_mirrors_sell_side(self):
        rnd = random.Random(3)
        for refill in m.REFILL:
            frames = []
            for t in range(0, 20_001, 1000):
                bids = [(p, rnd.randint(1, 9)) for p in range(1000 - rnd.randint(0, 3), 990, -1) if rnd.random() < .8 or p == 991]
                frames.append((t, bids, [(1010, 5)]))
            back = [(t, [(990, 5)], [(2000 - p, q) for p, q in b]) for t, b, _ in frames]
            kw = dict(qty=30, plan='twap', refill=refill, pause=3000, deadline=20_000)
            a, b = sim(frames, 'sell', **kw), sim(back, 'buy', **kw)
            self.assertEqual((a['loss'], a['open'], [(2000 - p, q) for p, q in a['fills']]),
                             (b['loss'], b['open'], b['fills']))

    def test_never_more_than_shown_plus_growth(self):
        rnd = random.Random(2)
        for _ in range(300):
            led = {k: m.Ledger('sell', k) for k in ('none', 'observed')}
            limit, prev, taken = {}, {}, {k: {} for k in led}
            for _ in range(12):
                rows = [(p, rnd.randint(1, 20)) for p in range(100, 94, -1) if p == 95 or rnd.random() < .8]
                now = dict(rows)
                for p in range(95, 101):
                    q = now.get(p, 0)
                    limit[p] = limit.get(p, 0) + max(0, q - prev.get(p, 0))
                    prev[p] = q
                want = rnd.randint(0, 25)
                for k, x in led.items():
                    x.observe(rows)
                    for p, q in x.take(want):
                        self.assertLessEqual(q, now[p])
                        taken[k][p] = taken[k].get(p, 0) + q
                for p, q in taken['observed'].items():
                    self.assertLessEqual(q, limit[p])


class Plans(unittest.TestCase):
    def test_future_frames_are_not_used(self):
        a = every(1000, 60_000)
        b = [f if f[0] <= 100 else (f[0], [(1, 1)], [(2, 1)]) for f in a]
        self.assertEqual(sim(a), sim(b))

    def test_stale_gap_and_missing_start(self):
        self.assertIn('нет свежей', sim([(5, BIDS, ASKS)])['status'])
        self.assertIn('нет свежей', sim([(0, None, None)])['status'])
        frames = [(0, BIDS, ASKS), (50, None, None)]
        self.assertEqual(sim(frames)['open'], BIG)
        self.assertEqual(sim([(0, BIDS, ASKS)], max_age=99)['open'], BIG)
        self.assertEqual(sim([(0, BIDS, ASKS)], max_age=100)['open'], 0)

    def test_missed_parts_go_to_deadline(self):
        frames = [f for f in every(1000, 60_000) if not 5000 < f[0] < 58_000]
        r = sim(frames, plan='twap')
        self.assertEqual((r['open'], r['time']), (0, 60_000))

    def test_falling_price_makes_waiting_worse_even_with_full_refill(self):
        def falling(t):
            k = t // 2000
            return [(p - k, q) for p, q in BIDS], [(p - k, q) for p, q in ASKS]
        a, b = (sim(every(1000, 60_000, falling), plan=p, refill='full') for p in ('whole', 'twap'))
        self.assertGreater(b['loss'], a['loss'])

    def test_recovery_waits_for_growth(self):
        full, thin = ([(100, 50), (99, 500)], [(101, 9)]), ([(100, 5), (99, 500)], [(101, 9)])
        frames = [(t, *(thin if 1000 <= t < 5000 else full)) for t in range(0, 20_001, 1000)]
        kw = dict(qty=100, parts=2, band_bps=0, recovered='0.5', deadline=20_000, max_age=2000)
        r = sim(frames, plan='recovery', refill='observed', **kw)
        self.assertEqual((r['fills'], r['time']), ([(100, 50), (100, 45), (99, 5)], 5100))

    def test_limit_queue_through_and_deadline(self):
        frames = [(t, [(100, 50)], [(101, 30)]) for t in range(0, 10_001, 500)]
        kw = dict(qty=20, plan='limit', deadline=10_000)
        def run(*trades):
            r = sim(frames, trades=trades, **kw)
            return r['maker'], r['fills']
        self.assertEqual(run(), ([], [(100, 20)]))
        self.assertEqual(run((1000, 101, 30, 'buy')), ([], [(100, 20)]))           # только очередь впереди
        self.assertEqual(run((1000, 101, 42, 'buy')), ([(101, 12)], [(100, 8)]))
        self.assertEqual(run((1000, 102, 5, 'buy')), ([(101, 5)], [(100, 15)]))
        self.assertEqual(run((1000, 101, 99, 'sell'), (50, 101, 99, 'buy'), (10_000, 101, 99, 'buy')),
                         ([], [(100, 20)]))

    def test_costs_and_spread_are_counted_once(self):
        r = sim([(0, [(100, 5), (98, 5)], [(104, 9)])], qty=10, deadline=500)
        self.assertEqual((r['loss'], r['loss_mid'], r['vwap']), (10, 30, 99))
        self.assertEqual(r['fee'], F(990 * 4, 10_000))
        self.assertEqual(r['total'], r['loss'] + r['fee'])

    def test_card_adds_up_both_ways(self):
        for long, target in ((True, 5954), (False, 5609)):
            c = m.card(BIDS, ASKS, long, BIG, target, '0.04')
            self.assertEqual(c['net'], c['gross'] - c['entry'] - c['exit'] - c['fee'])
        self.assertIsNone(m.card(BIDS, ASKS, True, 10 ** 12, 5954, '0.04'))

    def test_broken_books_are_refused(self):
        for bids, asks in [([(100, 1)], [(100, 1)]), ([(99, 1), (100, 1)], [(101, 1)]), ([(100, 0)], [(101, 1)]),
                           ([(100, 1), (100, 1)], [(101, 1)]), ([], [(101, 1)]), ([(100.5, 1)], [(101, 1)])]:
            with self.assertRaises(ValueError):
                m.check_book(bids, asks)


if __name__ == '__main__':
    unittest.main()
