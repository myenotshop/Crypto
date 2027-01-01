"""python3 -m unittest test_prices — без сети."""
import datetime as dt
import io
import unittest
import zipfile

import prices as P

UTC = dt.timezone.utc


def rec(level, a, b, coins=None, id='X'):
    day = lambda s: P.seen.when(s) if s else None
    return {'id': id, 'level': level, 'a': day(a), 'b': day(b), 'coins': coins}


def bars(n, start=0, step=900000):
    return [[start + i * step, 10 + i, 12 + i, 9 + i, 11 + i, 5.0] for i in range(n)]


def hour(g):
    return [g[0][0], g[0][1], max(r[2] for r in g), min(r[3] for r in g), g[-1][4], sum(r[5] for r in g)]


class T(unittest.TestCase):
    def test_parts(self):
        self.assertAlmostEqual(sum(v[0] for v in P.PARTS.values()), 1)
        self.assertEqual(P.part('1000SHIBUSDT'), P.part('SHIBUSDT'))
        self.assertEqual(P.part('MATICUSDT'), P.part('POLUSDT'))
        names = [f'C{i}USDT' for i in range(4000)]
        for name, (width, *_) in P.PARTS.items():
            self.assertAlmostEqual(sum(P.part(s) == name for s in names) / 4000, width, delta=.03)

    def test_windows_apart(self):
        w = [P.window(n) for n in P.PARTS]
        for (a, b), (c, d) in zip(w, w[1:]):
            self.assertGreaterEqual(c - b, P.GAP)
        # До занятых всеми монетами месяцев 2022 и 2025 года тоже не меньше 30 дней.
        self.assertGreaterEqual(w[0][0] - dt.datetime(2022, 8, 1, tzinfo=UTC), P.GAP)
        self.assertGreaterEqual(dt.datetime(2025, 1, 1, tzinfo=UTC) - w[-1][1], P.GAP)

    def test_touched(self):
        ask = lambda *r: P.touched([rec(*r)], 'AAAUSDT', 'экзамен')        # 01.07.2023 – 01.05.2024
        for level in ('цена', 'исход'):
            self.assertEqual(ask(level, '2023-08-01', '2023-08-02')[0], ['X'])
            self.assertEqual(ask(level, '2023-05-01', '2023-06-02')[0], ['X'])
            self.assertEqual(ask(level, '2023-05-01', '2023-06-01')[0], [])
            self.assertEqual(ask(level, '2024-05-30', '2024-07-01')[0], ['X'])
            self.assertEqual(ask(level, '2024-05-31', '2024-07-01')[0], [])
            self.assertEqual(ask(level, None, '2023-01-01')[0], [])
            self.assertEqual(ask(level, '2023-01-01', None)[0], ['X'])
        self.assertEqual(ask('цена', '2023-08-01', '2023-08-02', {'AAA'})[0], ['X'])
        self.assertEqual(ask('цена', '2023-08-01', '2023-08-02', {'BBB'}), ([], []))
        self.assertEqual(ask('качество', '2024-02-01', '2024-03-01'), ([], ['X']))
        self.assertEqual(ask('качество', '2024-05-01', '2024-06-01'), ([], []))
        self.assertEqual(ask('неизвестно', None, None), ([], []))

    def test_split_table_is_honest(self):
        rows, reg = P.table('split.csv'), [r for r in P.seen.load() if not r['id'].startswith('L2-')]
        self.assertGreater(len(rows), 200)
        for r in rows:
            self.assertEqual(r['часть'], P.part(r['монета']))
            if not r['не берём']:
                self.assertEqual(P.touched(reg, r['монета'], r['часть'])[0], [], r['монета'])
                self.assertNotIn(r['монета'], P.NOT_COINS)
        plain = {}
        for r in rows:
            plain.setdefault(P.seen.plain(r['монета'][:-4]), set()).add(r['часть'])
        self.assertTrue(all(len(x) == 1 for x in plain.values()))

    def test_hours(self):
        q = bars(12)
        q[6][3], q[9][2] = 1, 99                        # край часа не в первой и не в последней свече
        h = [hour(q[i:i + 4]) for i in (0, 4, 8)]
        self.assertTrue(P.same_hours(q, h))
        for i in range(1, 6):
            bad = [list(x) for x in h]
            bad[1][i] += 4 if i == 5 else .5
            self.assertFalse(P.same_hours(q, bad), i)
        near = [r[:5] + [r[5] + 2] for r in h]          # оборот M15 округлён до доллара
        self.assertTrue(P.same_hours(q, near))
        self.assertFalse(P.same_hours(q, h[:2]))
        empty, busy = [[10800000, 1, 1, 1, 1, 0.0]], [[10800000, 1, 1, 1, 1, 2.0]]
        self.assertTrue(P.same_hours(q, h + empty))
        self.assertFalse(P.same_hours(q, h + busy))

    def test_header(self):
        def made(text):
            f = io.BytesIO()
            with zipfile.ZipFile(f, 'w') as z:
                z.writestr('x.csv', text)
            return f.getvalue()
        self.assertEqual(P.unpack(made('open_time,open\n1,2\n3,4\n')), (['1,2', '3,4'], True))
        self.assertEqual(P.unpack(made('1,2\r\n3,4\r\n')), (['1,2', '3,4'], False))

    def test_finger(self):
        q = bars(5)
        other = [list(r) for r in q]
        other[3][4] += 1e-9
        self.assertNotEqual(P.finger(q), P.finger(other))
        self.assertEqual(P.finger(q), P.finger([r[:5] + [9] for r in q]))

    def test_closed_parts(self):
        for name in ('экзамен', 'запас'):
            for why in ('', 'просто'):
                with self.assertRaisesRegex(SystemExit, 'закрыт до экзамена'):
                    P.fetch(name, '/nonexistent/x', why)
        with self.assertRaisesRegex(SystemExit, 'Часть'):
            P.fetch('другое', '/nonexistent/x', 'кто и зачем')


if __name__ == '__main__':
    unittest.main()
