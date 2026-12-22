import csv, io, json, pathlib, tempfile, unittest, zipfile
import sel, fetch, coverage, live_check

def flat(n, q=1e6, p=100.0): return [(p, p * 1.001, p * .999, p, q)] * n
class T(unittest.TestCase):
    def bars(self, **k):
        b = flat(600); b[299] = (k.get('o', 100.0), k.get('h', 101.0), k.get('l', 100.0), k.get('c', 100.5), k.get('q', 2e6)); return b
    def st(self, b, i=300, t=2e7): return sel.status(b, i, t)
    def test_thresholds_inclusive(self):
        self.assertEqual(self.st(self.bars()), 'candle_pass')
        self.assertEqual(self.st(self.bars(q=1999999.99)), 'normal_volume')
        self.assertEqual(self.st(self.bars(h=100.999)), 'narrow_range')
        self.assertEqual(self.st(self.bars(), t=9999999.99), 'low_24h')
        self.assertEqual(self.st(self.bars(), t=1e7), 'candle_pass')
    def test_decimal_boundary(self):          # ровно 1 % в десятичных числах, меньше в двоичных
        self.assertLess((0.00505 - 0.005) / 0.005 * 100, 1)
        self.assertEqual(self.st(self.bars(o=0.005, h=0.00505, l=0.005, c=0.005)), 'candle_pass')
    def test_low5_before_ratio(self):
        b = flat(600, q=1e3); b[299] = (100.0, 102.0, 100.0, 101.0, 99999.0); self.assertEqual(self.st(b), 'low_5m')
    def test_gap_invalid(self):
        b = self.bars(); b[290] = None; self.assertEqual(self.st(b), 'gap')
        b = self.bars(); b[290] = (100.0, 99.0, 98.0, 100.0, 1e6); self.assertEqual(self.st(b), 'invalid')
        b = flat(600, q=0.0); self.assertEqual(self.st(b), 'invalid')
        self.assertEqual(self.st(self.bars(), i=12), 'gap')
    def test_no_lookahead(self):              # изменение блока i и всех следующих не меняет состояние на границе i
        a, b = self.bars(), self.bars()
        for j in range(300, 600): b[j] = (1.0, 900.0, .5, 7.0, 9e9)
        ta, tb = sel.turnovers(a), sel.turnovers(b)
        self.assertEqual([sel.status(a, i, ta[i]) for i in range(301)], [sel.status(b, i, tb[i]) for i in range(301)])
    def test_turnover_window(self):
        b = [(1.0, 1.0, 1.0, 1.0, float(j)) for j in range(400)]; t = sel.turnovers(b)
        self.assertEqual(t[300], sum(range(12, 300))); self.assertEqual(t[288], sum(range(288)))
    def test_excursion(self):
        b = flat(100); b[10] = (100.0, 104.0, 97.0, 100.0, 1.0); b[81] = (100.0, 100.0, 100.0, 102.0, 1.0)
        u, d, f = sel.excursion(b, 10); self.assertAlmostEqual(u, 4); self.assertAlmostEqual(d, 3); self.assertAlmostEqual(f, 2)
        self.assertIsNone(sel.excursion(b, 40)); b[12] = None; self.assertIsNone(sel.excursion(b, 10))
    def test_series_rejects(self):
        r = (sel.ms('2026-01-01'), '1', '1', '1', '1', '1')
        with self.assertRaises(ValueError): sel.series([r, r], r[0], 3)
        with self.assertRaises(ValueError): sel.series([(r[0] + 1,) + r[1:]], r[0], 3)
        self.assertEqual(sel.series([r], r[0], 2)[1], None)
    def test_reserve_closed(self):
        for n in ('X-1d-2026-07.zip', 'X-5m-2026-12-21.zip', 'X-5m-2027-01-01.zip'):
            with self.assertRaises(SystemExit): fetch.guard(n)
        fetch.guard('X-5m-2026-06-30.zip'); self.assertTrue(all(d < sel.RESERVE for d in sel.DAYS))
    def test_han_ticker(self): self.assertEqual(fetch.address('k/龙虾USDT.zip'), '/k/%E9%BE%99%E8%99%BEUSDT.zip')
    def test_exact_move(self): self.assertTrue(coverage.moved((3 - 4e-16, 0, 0))); self.assertFalse(coverage.moved((2.99999, 2.9, 5)))
    def test_ideas(self):
        p = {5, 6, 7, 9, 100}; self.assertEqual(coverage.ideas(p, 1, 200), [5, 9, 100]); self.assertEqual(coverage.independent([5, 9, 76, 77, 100]), [5, 77])
    def test_match_ignores_future(self):      # кандидат, попавший в список ПОЗЖЕ, остаётся допустимым; РАНЬШЕ — нет
        x = lambda p: {'pass': p, 'vol': [.5] * 700, 't24': [2e7] * 700, 'uni': set(range(700))}
        self.assertEqual(coverage.match('S', 400, {'S': x({400}), 'A': x({399}), 'B': x({405})}), 'B')
        self.assertIsNone(coverage.match('S', 400, {'S': x({400}), 'A': x({330})}))
        y = x(set()); y['vol'] = [.9] * 700; self.assertIsNone(coverage.match('S', 400, {'S': x({400}), 'A': y}))
        y = x(set()); y['t24'] = [9e7] * 700; self.assertIsNone(coverage.match('S', 400, {'S': x({400}), 'A': y}))
    def test_live_pairs(self):
        cols = 'symbol status q5 median ratio range spread change turnover24 open high low close bid ask quoteAgeS'.split()
        def rec(T, st, q='2000000'): return {'kind': 'ok', 'T': T, 'key': T + 25000, 'cols': cols, 'rows': [['XUSDT', st, q, '1000000', '2', '1', '0.01', '0.5', '20000000', '100', '101', '100', '100.5', '1', '1', '0']]}
        b = self.bars(); t0 = 0; T = 300 * sel.STEP
        r = live_check.pair_blocks([rec(T, 'active')], {'XUSDT': (t0, b)}); self.assertEqual((r['pairs'], r['same_decision']), (1, 1))
        r = live_check.pair_blocks([rec(T, 'wide_spread')], {'XUSDT': (t0, b)}); self.assertEqual(r['unavailable'], {'wide_spread': 1})
        r = live_check.pair_blocks([rec(T, 'active', '1900000')], {'XUSDT': (t0, b)}); self.assertEqual(len(r['diff']), 1)
        r = live_check.pair_blocks([rec(T, 'active')], {}); self.assertEqual((r['pairs'], r['no_archive']), (0, 1))

if __name__ == '__main__': unittest.main()
