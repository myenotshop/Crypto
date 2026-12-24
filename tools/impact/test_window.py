"""Контракт окна и край глубины. Только искусственные данные."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import impact
import window

Z = 1_798_102_800_000


def sample():
    """Два кадра и сделки из примера Людочки, приведённые к контракту."""
    return dict(symbol='STRKUSDT', price_scale=100000, quantity_scale=10,
                segment=dict(id='s1', start=Z, end=Z + 100, reason='gap'), t0=Z, deadline=Z + 100,
                frames=[[Z, [[5950, 200], [5949, 100]], [[5951, 250]]], [Z + 100, [[5950, 100]], [[5951, 150]]]],
                bid_edge=[5949, 5949], ask_edge=[5951, 5951],
                trades=[[Z + 70, 5950, 100, 'sell']], qty_source=['nq'])


ARGS = dict(latency=10, max_age=100, taker_pct='0.04', maker_pct='0.04')


def sim(w, side='sell', qty=250, plan='whole', **kw):
    return window.simulate(w, side, qty, plan, **{**ARGS, **kw})


class Contract(unittest.TestCase):
    def refuse(self, why, change, plan='whole', **kw):
        w = sample()
        change(w)
        with mock.patch.object(impact, 'simulate', side_effect=AssertionError('дошло до simulate')), \
                self.assertRaisesRegex(window.Rejected, why):
            sim(w, plan=plan, **kw)

    def test_good_window(self):
        r = sim(json.loads(json.dumps(sample())))
        self.assertEqual((r['fills'], r['open'], r['segment']), ([(5950, 200), (5949, 50)], 0, 's1'))

    def test_input_is_not_changed_and_state_is_fresh(self):
        w = sample()
        keep = copy.deepcopy(w)
        self.assertEqual(sim(w), sim(w))
        self.assertEqual(w, keep)

    def test_every_field_is_required(self):
        for k in window.FIELDS:
            self.refuse('нет полей: ' + k, lambda w: w.pop(k))
        for k in ('id', 'start', 'end', 'reason'):
            self.refuse('segment', lambda w: w['segment'].pop(k))

    def test_gap(self):
        self.refuse('разрыв', lambda w: w['frames'].__setitem__(1, [Z + 100, None, None]))

    def test_bounds(self):
        def put(path, value):
            def f(w):
                for k in path[:-1]:
                    w = w[k]
                w[path[-1]] = value
            return f
        for path, value, why in [
                (['t0'], Z - 1, 'границы'), (['deadline'], Z + 101, 'границы'), (['deadline'], Z, 'границы'),
                (['segment', 'end'], Z + 99, 'границы'), (['segment', 'start'], Z + 1, 'границы'),
                (['t0'], Z // 1000, 'мс UTC'), (['t0'], Z * 1000, 'мс UTC'), (['t0'], float(Z), 'мс UTC'),
                (['frames', 1, 0], Z + 101, 'вне сегмента'), (['frames', 0, 0], Z - 1, 'вне сегмента'),
                (['frames', 1, 0], Z, 'не растёт'),
                (['trades', 0, 0], Z + 101, 'вне сегмента'), (['trades', 0, 0], Z - 1, 'вне сегмента'),
                (['trades', 0, 3], 'SELL', 'сторона'), (['trades', 0, 2], 0, 'количество'),
                (['trades', 0, 1], 5950.0, 'цена'), (['qty_source'], [], 'qty_source'),
                (['qty_source'], ['x'], 'qty_source'), (['price_scale'], 10000, 'price_scale'),
                (['quantity_scale'], 10.0, 'quantity_scale'), (['symbol'], 'ETHUSDT', 'symbol'),
                (['frames'], [], 'нет кадров'), (['frames', 0, 1], [], 'кадр 0: пустая'),
                (['frames', 0, 1, 0, 1], True, 'кадр 0'), (['frames', 0, 1, 0, 0], 5951, 'покупка не ниже')]:
            with self.subTest(path=path, value=value):
                self.refuse(why, put(path, value))
        self.refuse('убывает', lambda w: w.update(trades=[[Z + 9, 1, 1, 'buy'], [Z + 8, 1, 1, 'buy']],
                                                  qty_source=['nq'] * 2))

    def test_edges(self):
        for value, why in [([5949], 'не параллелен'), ([5949, None], 'нет края'), ([5949, 0], 'нет края'),
                           ([5950, 5949], 'за краем'), ([5949, 5951], 'за краем'), (None, 'не параллелен')]:
            self.refuse(why, lambda w: w.update(bid_edge=value))
        self.refuse('за краем', lambda w: w.update(ask_edge=[5950, 5951]))

    def test_freshness_over_whole_window(self):
        old = 'старше max_age'
        self.refuse(old, lambda w: None, max_age=99)
        def later(w):
            w['segment']['end'] = w['deadline'] = Z + 201
        self.refuse(old, later)
        def early(w):
            w['frames'][0][0] = Z - 101
            w['segment']['start'] = Z - 101
        self.refuse(old, early, max_age=100)
        self.refuse('к моменту решения', lambda w: w['frames'][0].__setitem__(0, Z + 1))
        w = sample()                                       # пауза до окна расчёту не мешает
        w['segment']['start'] = Z - 5000
        w['frames'].insert(0, [Z - 5000, *w['frames'][0][1:]])
        w['bid_edge'].insert(0, 5949)
        w['ask_edge'].insert(0, 5951)
        self.assertEqual(sim(w)['open'], 0)
        for bad in (0, None, 1.5):
            self.refuse('max_age', lambda w: None, max_age=bad)
        with self.assertRaises(TypeError):
            window.simulate(sample(), 'sell', 1, 'whole', latency=10, taker_pct='0', maker_pct='0')

    def test_arguments_come_from_window(self):
        for kw in (dict(t0=Z), dict(trades=[])):
            with self.assertRaises((window.Rejected, TypeError)):
                sim(sample(), **kw)
        self.refuse('latency', lambda w: None, latency=101)
        self.refuse('количество', lambda w: None, qty=0)

    def test_limit_needs_nq(self):
        mixed = lambda w: w.update(qty_source=['q'])
        self.refuse('nq', mixed, plan='limit')
        w = sample()
        mixed(w)
        self.assertEqual(sim(w)['open'], 0)                # рыночным планам nq не нужен
        w['t0'] = Z + 80                                   # сделка раньше окна решению не мешает
        self.assertEqual(sim(w, plan='limit', qty=5)['open'], 0)

    def test_limit_fill_after_queue(self):
        w = sample()
        w.update(trades=[[Z + 70, 5951, 260, 'buy']])
        self.assertEqual(sim(w, plan='limit', qty=50)['maker'], [(5951, 10)])

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'w.json'
            for text, age, code, word in [(json.dumps(sample()), '100', 0, 'ПРИНЯТО'),
                                          (json.dumps(sample()), '50', 1, 'max_age'), ('{', '50', 1, 'ОТКЛОНЕНО')]:
                f.write_text(text, encoding='utf-8')
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(window.main([str(f), age]), code)
                self.assertIn(word, out.getvalue())


class Edge(unittest.TestCase):
    def after_return(self, edge):
        led = impact.Ledger('sell', 'observed')
        led.observe([(5950, 200), (5949, 100)], 5949)
        led.take(300)
        led.observe([(5950, 100)], edge)
        led.observe([(5950, 100), (5949, 100)], 5949)
        return dict(led.available())[5949]

    def test_zero_inside_and_unknown_outside(self):
        self.assertEqual(self.after_return(5949), 100)     # уровень исчез и появился заново
        self.assertEqual(self.after_return(5950), 0)       # цену просто не было видно

    def test_edge_through_simulate_on_both_sides(self):
        for side in ('sell', 'buy'):
            for edge, left in ((99, 0), (100, 10)):
                frames = [(0, [(100, 5), (99, 10)], 99), (1, [(100, 5)], edge), (2, [(100, 5), (99, 10)], 99)]
                far = [(300, 1)] if side == 'sell' else [(1, 1)]
                if side == 'sell':
                    data = [(t, b, far, e, 300) for t, b, e in frames]
                else:
                    data = [(t, far, [(200 - p, q) for p, q in b], 1, 200 - e) for t, b, e in frames]
                r = impact.simulate(data, side, 25, 'twap', t0=0, deadline=2, latency=0, max_age=1, parts=1,
                                    pause=1, refill='observed', taker_pct='0', maker_pct='0')
                self.assertEqual((r['filled'], r['open']), (25 - left, left), (side, edge))

    def test_depth_uses_edge(self):
        self.assertEqual(impact.depth([(1000, 1)], '0.5'), (1000, False))
        self.assertEqual(impact.depth([(1000, 1)], '0.5', 995), (1000, True))
        self.assertEqual(impact.depth([(1000, 1)], '0.5', 996), (1000, False))

    def test_recovery_band_must_be_known(self):
        w = sample()
        kw = dict(plan='recovery', recovered='0.5', parts=2)
        self.assertIn('за край', sim(w, band_bps=2, **kw)['status'])
        w['bid_edge'] = [5948, 5949]
        self.assertNotIn('за край', sim(w, band_bps=2, **kw)['status'])

    def test_level_outside_edge_is_refused_by_model_too(self):
        with self.assertRaises(ValueError):
            impact.Replay([(0, [(100, 1), (99, 1)], [(101, 1)], 100, 101)], 'sell', 'none', 1)


if __name__ == '__main__':
    unittest.main()
