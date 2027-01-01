"""python3 -m unittest test_prices — без сети."""
import datetime as dt
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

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
        # Монета вышла в 01:20: неполная свеча 01:15 отброшена, этот час не сверяется, остальные — да.
        late, born = q[6:], 3600000 + 20 * 60000
        self.assertTrue(P.same_hours(late, h[1:], born))
        self.assertFalse(P.same_hours(late, h[1:]))
        self.assertFalse(P.same_hours(late, h[1:2], born))
        self.assertFalse(P.same_hours(q[4:], [[*h[1][:4], 0, h[1][5]], h[2]], 3600000))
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

    def run_fetch(self, name, why='', got=None, twice=False):
        """Сети нет: load и чтение подменены. Возвращает имена файлов и запись об открытии."""
        def load(symbol, part, pool, files):
            files[symbol + '-15m-2023-01'] = 'текст'
            return got or ['', '', '', '', 3, 1, '0', '', '', 0, 'метка', '']
        with tempfile.TemporaryDirectory() as t, mock.patch.object(P, 'HERE', Path(t)), mock.patch.object(P, 'load', load), \
                mock.patch.object(P.C, 'read', side_effect=AssertionError('сеть')), mock.patch('builtins.print'):
            Path(t, 'result.csv').write_text('монета,часть,отпечаток,не берём\nA,учёба,метка,\nB,экзамен,метка,\nC,экзамен,метка,плохая\nD,запас,метка,\n', encoding='utf8')
            if twice:
                Path(t, 'x').mkdir()
            note, error = Path(t, 'opened.txt'), None
            try:
                P.fetch(name, Path(t, 'x'), why)
            except (SystemExit, FileExistsError) as e:
                error = e
            files = sorted(p.name for p in Path(t, 'x').glob('*')) if Path(t, 'x').exists() else None
            return files, note.read_text(encoding='utf8') if note.exists() else '', error

    def test_closed_parts(self):
        for name in ('экзамен', 'запас'):
            for why in ('', 'просто'):
                files, note, e = self.run_fetch(name, why)
                self.assertIn('закрыт до экзамена', str(e))
                self.assertEqual((files, note), (None, ''))
        self.assertIn('Часть', str(self.run_fetch('другое', 'кто и зачем')[2]))

    def test_fetch(self):
        self.assertEqual(self.run_fetch('учёба'), (['A-15m-2023-01.zip'], '', None))
        files, note, e = self.run_fetch('экзамен', 'Светочка  сдаёт')
        self.assertEqual((files, e), (['B-15m-2023-01.zip'], None))
        self.assertRegex(note, r'^\d{4}-\d\d-\d\d \d\d:\d\d UTC · экзамен · Светочка сдаёт\n$')
        self.assertRegex(self.run_fetch('запас', 'Светочка сдаёт')[1], 'запас')
        for bad in ('другая', ''), ('метка', 'H1 не сошёлся'):
            files, _, e = self.run_fetch('учёба', got=[''] * 10 + list(bad))
            self.assertEqual((files, e.code), ([], 1))
        files, note, e = self.run_fetch('экзамен', 'Светочка сдаёт', twice=True)
        self.assertIsInstance(e, FileExistsError)
        self.assertEqual(note, '')

    def test_network_keeps_table(self):
        for code, stop in ('network', True), ('file', False):
            def load(*_):
                raise P.C.Refused(code)
            with tempfile.TemporaryDirectory() as t, mock.patch.object(P, 'HERE', Path(t)), mock.patch.object(P, 'load', load), mock.patch('builtins.print'):
                Path(t, 'split.csv').write_text('монета,часть,не берём\nA,учёба,\n', encoding='utf8')
                Path(t, 'result.csv').write_text('прежнее', encoding='utf8')
                if stop:
                    self.assertRaises(P.C.Refused, P.verify)
                else:
                    P.verify()
                self.assertEqual(Path(t, 'result.csv').read_text(encoding='utf8') == 'прежнее', stop)

    def test_load_trims_files(self):
        """Неполная первая свеча и пустой хвост после снятия в файлы не попадают."""
        a = P.C.edge('2022-09')[0]
        n = 96 * 30
        row = lambda t, step: ','.join(map(str, [t, 1, 2, 1, 2, 5, t + step - 1, 5, 1, 1, 1, 0]))
        good = [[a + i * 900000, 1.0, 2.0, 1.0, 2.0, 5.0] for i in range(1, n - 8)]
        made = {'15m': [row(a + i * 900000, 900000) for i in range(n)], '1h': [row(a + i * 3600000, 3600000) for i in range(n // 4)]}
        def zipped(url):
            f = io.BytesIO()
            with zipfile.ZipFile(f, 'w') as z:
                z.writestr('x.csv', '\n'.join(made[url.split('-')[-3]]))
            return f.getvalue()
        files = {}
        with mock.patch.object(P.C, 'load', lambda *_: {'rows': good, 'check': {'listed': a + 60000, 'ended': None}}), mock.patch.object(P.C, 'bars', lambda *_: []), mock.patch.object(P.C, 'read', zipped), \
                mock.patch.object(P, 'FULL_MONTHS', 0), mock.patch.object(P, 'same_hours', lambda q, h, born: born == a + 60000), P.futures.ThreadPoolExecutor(2) as pool:
            got = P.load('AAAUSDT', 'учёба', pool, files)
        times = {k[8:-8]: [int(x.split(',')[0]) for x in v.split('\n')[1:-1]] for k, v in files.items()}
        self.assertEqual(times['15m'], [r[0] for r in good])
        self.assertEqual((times['1h'][0], times['1h'][-1]), (a + 3600000, a + (n // 4 - 3) * 3600000))
        self.assertTrue(all(v.startswith('open_time,') for v in files.values()))
        self.assertEqual((got[9], got[11]), (2, ''))


if __name__ == '__main__':
    unittest.main()
