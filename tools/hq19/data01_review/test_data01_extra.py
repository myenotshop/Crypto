"""Дополнение к test_data01.py Людочки: 11 мест, которые её тесты не держали. Положить рядом с candles.py. Без сети, секунды."""
import contextlib, io, json, tempfile, unittest
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch
import candles as C

S, MONTH = 'XUSDT', '2024-01'
T, END = C.edge(MONTH)
M, H, Q = C.MINUTE, C.HOUR, 15 * C.MINUTE


def bar(t, v=1, size=M): return [t, 1, 2, 1, 1, v, t + size - 1]


class Extra(unittest.TestCase):
    def refused(self, code, f, *a):
        with self.assertRaises(C.Refused) as e: f(*a)
        self.assertEqual(e.exception.code, code)

    def test_number_lost_in_float(self):
        for x in (D('1e-400'), 10 ** 400, D('1e400')): self.assertFalse(C.number(x), x)
        for x in (0, D(0), D('0.5'), 1.5): self.assertTrue(C.number(x), x)

    def test_window_types(self):
        good = [bar(T)]
        for a in ((float(T), T + M, END), (T, float(T + M), END), (T, T + M, None), (T, T + M, float('nan')), (T, T + M, END, float(T)), (T, T + M, END, None, float(T + M)), (T, T + M, END, None, True)):
            self.refused('window', C.complete, good, '1m', *a)
        for a in ((T + H, T), (T, T), (float(T), T + H), (T, T + H, float(T))): self.refused('funding_window', C.payments, [[T, 1, 0]], *a)

    def test_text_numbers(self):
        for x in ('١', '1_0', '+1', ' 1', ''):
            with self.assertRaises(ValueError): C.integer(x)
        with self.assertRaises(ValueError): C.decimal('1_0')

    def run_load(self, minute, quarter, first, last):
        index = ''.join(f'<Key>x/{S}-1m-{m}.zip</Key>' for m in minute).encode()
        def bars(symbol, frame, month): return (minute if frame == '1m' else quarter)[month]
        pool = type('Pool', (), {'map': staticmethod(map)})
        with patch.object(C, 'read', return_value=index), patch.object(C, 'bars', side_effect=bars), patch.object(C, 'rates', side_effect=lambda s, m: [[T + i * 8 * H, 8, D(0)] for i in range(93)] if m == MONTH else []), \
                patch.object(C, 'months', side_effect=lambda s, f: list(minute if f == '1m' else quarter)):
            return C.load(S, '15m', first, last, pool)

    def test_copies_are_reported_from_each_boundary(self):
        n = (END - T) // M; whole = [bar(T + i * M) for i in range(n)]; quarters = [bar(T + i * Q, size=Q) for i in range(n // 15)]
        out = self.run_load({MONTH: whole[:1] + whole}, {MONTH: quarters}, MONTH, MONTH)                       # только листинг
        self.assertEqual(out['check'].get('m1_copies_removed'), {MONTH: 1})
        alive = n - 2 * 1440; minute = [bar(T + i * M, int(i < alive)) for i in range(n)]
        out = self.run_load({'2023-12': [], MONTH: minute + minute[-1:]}, {MONTH: [bar(T + i * Q, int(i * 15 < alive), Q) for i in range(n // 15)]}, MONTH, MONTH)      # только конец
        self.assertEqual((out['check']['listed'], out['check']['ended']), (None, T + alive * M))
        self.assertEqual(out['check'].get('m1_copies_removed'), {MONTH: 1})
        self.assertTrue(all(type(r[5]) is int for r in out['rows'])); self.assertTrue(json.dumps(out['rows'][0]).endswith(' 1]'))


if __name__ == '__main__': unittest.main()
