"""python3 -m unittest -v test_data01 — синтетика DATA01, без сети."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import candles as C

S, MONTH = 'XUSDT', '2024-01'
T, END = C.edge(MONTH)
M, H, Q = C.MINUTE, C.HOUR, 15 * C.MINUTE


def bar(t=T, turnover=1, step=M):
    return [t, 1, 2, 1, 1, turnover, t + step - 1]


def csv(t=T, price='1', amount='1', step=M):
    return list(map(str, [t, price, 2, 1, 1, 3, t + step - 1, amount, 1]))


class Data01(unittest.TestCase):
    def setUp(self):
        key = f'<Key>klines/{S}/1m/{S}-1m-{MONTH}.zip</Key>'.encode()
        stub = patch.object(C, 'read', return_value=key)
        stub.start()
        self.addCleanup(stub.stop)

    def refused(self, code, fn, *args):
        with self.assertRaises(C.Refused) as exc:
            fn(*args)
        self.assertEqual(exc.exception.code, code)

    def test_m1_proof_copy_is_one_minute(self):
        raw = [bar(), bar(), bar(T + M, 0)]
        with patch.object(C, 'bars', return_value=raw):
            self.assertEqual(C.minutes(S, MONTH), [raw[0], raw[2]])
            self.assertEqual(C.birth(S, MONTH), T)
        raw = [bar()] + [bar(T+i*M, 0) for i in range(1, 1441)]
        with patch.object(C, 'bars', return_value=raw[:-1] + [raw[-2]]):
            self.refused('end_unproven', C.death, S, MONTH, MONTH)
        with patch.object(C, 'bars', return_value=raw + [raw[-1]]):
            self.assertEqual(C.death(S, MONTH, MONTH), T + M)
        with patch.object(C, 'bars', return_value=raw[:700] + raw[701:]):
            self.refused('missing', C.death, S, MONTH, MONTH)

    def test_bad_m1_cannot_prove_either_boundary(self):
        good = [bar()] + [bar(T+i*M, 0) for i in range(1, 1441)]
        for name, raw in [
            ('conflict', [bar(turnover=0)] + good),
            ('bad close', [[*bar()[:-1], T+M]] + good[1:]),
            ('bad price', [bar(), [T+M, 1, 0, 1, 1, 0, T+2*M-1]] + good[2:]),
            ('negative', [bar(turnover=-1)] + good[1:]),
            ('bool', [bar(turnover=True)] + good[1:]),
            ('nan', [bar(turnover=float('nan'))] + good[1:]),
            ('outside', [bar(T-M)] + good),
            ('short', [bar()[:-1]] + good[1:]),
        ]:
            with patch.object(C, 'bars', return_value=raw):
                for fn, args in [(C.birth, (S, MONTH)), (C.death, (S, MONTH, MONTH))]:
                    with self.subTest(name=name, fn=fn.__name__), self.assertRaises(C.Refused):
                        fn(*args)

    def test_m1_tail_crosses_month(self):
        index = f'<Key>x/{S}-1m-2024-01.zip</Key><Key>x/{S}-1m-2024-02.zip</Key>'.encode()
        jan = [bar(END - 2*M), bar(END - M, 0)]
        feb = [bar(END+i*M, 0) for i in range(1439)]
        with patch.object(C, 'read', return_value=index), patch.object(C, 'bars', side_effect=[feb, jan]):
            self.assertEqual(C.death(S, MONTH, '2024-02'), END-M)
        with patch.object(C, 'read', return_value=index), patch.object(C, 'bars', side_effect=[feb[1:], jan]):
            self.refused('missing', C.death, S, MONTH, '2024-02')

    def test_exact_decimal_bar(self):
        x, y = '1.00000000000000001', '1.00000000000000002'
        self.assertEqual(float(x), float(y))
        for key in ('price', 'amount'):
            a, b = csv(**{key: x}), csv(**{key: y})
            with patch.object(C, 'table', return_value=[a, a]):
                raw = C.bars(S, '1m', MONTH)
                self.assertEqual(C.complete(raw, '1m', T, T+M, T+M)[1]['copies_removed'], 1)
            with patch.object(C, 'table', return_value=[a, b]):
                self.refused('conflict', C.complete, C.bars(S, '1m', MONTH), '1m', T, T+M, T+M)
                self.refused('conflict', C.minutes, S, MONTH)

    def test_exact_decimal_rate(self):
        a, b = [str(T), '1', '0.100000000000000001'], [str(T), '1', '0.100000000000000002']
        self.assertEqual(float(a[2]), float(b[2]))
        with patch.object(C, 'table', return_value=[a, a]):
            out, report = C.payments(C.rates(S, MONTH), T, T+H)
            self.assertEqual(out, [[T, .1]])
            self.assertEqual(report['copies_removed'], 1)
        with patch.object(C, 'table', return_value=[a, b]):
            self.refused('funding_conflict', C.payments, C.rates(S, MONTH), T, T+H)

    def test_values_have_strict_types_including_copies(self):
        for value in [True, None, '1', float('nan'), float('inf')]:
            for i in range(1, 6):
                bad = bar()
                bad[i] = value
                with self.subTest(i=i, value=value):
                    self.refused('values', C.complete, [bad], '1m', T, T+M, T+M)
        with self.assertRaises(C.Refused):
            C.complete([bar(), bar(turnover=True)], '1m', T, T+M, T+M)
        for bad in [bar()[:-1], [*bar(), 2], [*bar()[:-1], float(T + M - 1)]]:
            with self.subTest(bad=bad), self.assertRaises(C.Refused):
                C.complete([bad], '1m', T, T+M, T+M)
        for bad in [[T, True, 0], [T, 1, False], [T, 1, '0'], [T, 1, None],
                    [float(T), 1, 0], [T, 1., 0], [T, 1], [T, 1, 0, 0], [T, 1, float('inf')]]:
            with self.subTest(bad=bad), self.assertRaises(C.Refused):
                C.payments([[T, 1, 0], bad], T, T+H)

    def test_open_and_closed_boundaries(self):
        rows = [bar(T+i*M)[:6] for i in range(30)]
        for delta, n in ((-1, 0), (0, 1), (1, 1)):
            at = T + Q + delta
            before = C.group(C.available(rows, '1m', at), '1m', '15m')
            self.assertEqual(len(before), n)
            changed = [r if r[0]+M <= at else [r[0], 9, 9, 9, 9, 100] for r in rows]
            self.assertEqual(before, C.group(C.available(changed, '1m', at), '1m', '15m'))
        raw = [bar(T+i*Q, 0, Q) for i in range(96)]
        self.assertEqual(C.complete(raw[:-1], '15m', T, T+95*Q, END)[1]['longest_idle_hours'], 23.75)
        self.refused('no_trades', C.complete, raw, '15m', T, T+96*Q, END)

    def test_funding_boundaries(self):
        for shift in (-1000, 0, 1000):
            rows = [[T+i*H+shift, 1, -.01] for i in range(7)] + [[T+8*H+shift, 4, .01]]
            self.assertEqual(C.payments(rows, T, T+12*H)[1]['interval_change_unsure'], [T+8*H])
            self.refused('funding_missing', C.payments, rows[:3]+rows[4:], T, T+12*H)
        for shift in (-1001, 1001):
            self.refused('funding_grid', C.payments, [[T+shift, 1, 0]], T, T+H)

    def test_csv_numeric_fields_are_text(self):
        for item in [[str(T), True, '0'], [str(T), '1', False], [float(T), '1', '0']]:
            with self.subTest(item=item), patch.object(C, 'table', return_value=[item]):
                self.refused('unreadable', C.rates, S, MONTH)
        for i in (0, 1, 6, 7):
            item = csv()
            item[i] = True
            with self.subTest(i=i), patch.object(C, 'table', return_value=[item]):
                self.refused('unreadable', C.bars, S, '1m', MONTH)

    def test_m1_copies_counted_once_and_funding_stops_at_end(self):
        # И листинг, и снятие подтверждает один и тот же архив M1.
        def table(kind, name):
            if kind.startswith('fundingRate'):
                return [[str(T), '1', '.001'], [str(T+H), '1', '.002']]
            if kind.endswith('/1m'):
                return [csv()] + [csv(T+i*M, amount=int(i<60)) for i in range(60+1440)]
            return [csv(T+i*Q, step=Q) for i in range(4)]

        with tempfile.TemporaryDirectory() as root, contextlib.redirect_stdout(io.StringIO()), \
                patch.object(C, 'table', side_effect=table):
            dest = Path(root) / 'new'
            C.main(S, '15m', MONTH, MONTH, str(dest))
            report = json.loads((dest / 'check.jsonl').read_text(encoding='utf8'))
            self.assertEqual((report['listed'], report['ended']), (T, T+H))
            self.assertEqual(report['m1_copies_removed'], {MONTH: 1})
            self.assertEqual(report['copies_removed'], 0)
            data = json.loads((dest / (S+'.json')).read_text(encoding='utf8'))
            self.assertEqual(data['funding'], [[T, .001]])
            self.assertEqual(len(data['rows']), 4)

    def test_write_error_never_replaces_previous_export(self):
        with tempfile.TemporaryDirectory() as root, contextlib.redirect_stdout(io.StringIO()):
            dest = Path(root) / 'previous'
            dest.mkdir()
            keep = dest / 'XUSDT.json'
            keep.write_bytes(b'original')
            with self.assertRaises(SystemExit):
                C.main(S, '15m', MONTH, MONTH, str(dest))
            with patch.object(C, 'load', return_value={'symbol':S, 'rows':[], 'funding':[], 'check':{}}), \
                    patch.object(C.os, 'rename', side_effect=OSError('full disk')), self.assertRaises(OSError):
                C.main(S, '15m', MONTH, MONTH, str(Path(root) / 'new'))
            self.assertEqual(list(Path(root).iterdir()), [dest])
            self.assertEqual(keep.read_bytes(), b'original')


if __name__ == '__main__':
    unittest.main()
