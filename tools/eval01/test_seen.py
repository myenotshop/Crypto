import csv, tempfile, unittest
from pathlib import Path
import seen

def row(symbols='BTC', start='2026-03-01', end='2026-04-01', level='исход', id='X', source='док'):
    a, b = (seen.when(x) if x else None for x in (start, end))
    return dict(id=id, who='', symbols=symbols, series='', start=start, end=end, level=level, source=source, a=a, b=b,
                coins=None if symbols == '*' else frozenset(map(seen.plain, symbols.split())))

def ask(rows, s='BTCUSDT', a='2026-03-10', b='2026-03-20', asof='2027-01-01'): return seen.ask(rows, s, a, b, asof)

class Table(unittest.TestCase):
    """Примеры из CONDITIONS.md."""
    def test_inside(self): self.assertEqual(ask([row()])['verdict'], 'видели')
    def test_touching_day(self): self.assertEqual(ask([row(start='2026-03-19T23:59', end='2026-03-30')])['verdict'], 'видели')
    def test_next_window(self):
        r = ask([row()], a='2026-04-01', b='2026-04-10')
        self.assertEqual((r['verdict'], r['near'][0][1]), ('видели соседнее', 0))
        self.assertEqual(ask([row()], a='2026-02-10', b='2026-02-25')['near'][0][1], 4)
        self.assertEqual(ask([row()], a='2026-04-06', b='2026-04-10')['near'][0][1], 5)
        self.assertEqual(ask([row()], a='2026-04-30T23:59', b='2026-05-10')['verdict'], 'видели соседнее')
        self.assertEqual(ask([row()], a='2026-05-01', b='2026-05-10')['verdict'], 'нет записи')
        r = ask([row()], a='2023-01-01', b='2024-01-01')
        self.assertEqual((r['verdict'], len(r['near'])), ('нет записи', 1)); self.assertIn('790.0 дн.', seen.report('BTC', '2023-01-01', '2024-01-01', r))
    def test_other_coin(self): self.assertEqual(ask([row()], 'ETHUSDT')['verdict'], 'видели другую монету за это время')
    def test_no_record(self): self.assertEqual(ask([row('ETH')], a='2023-01-01', b='2023-02-01')['verdict'], 'нет записи')
    def test_unknown_dates(self):
        self.assertEqual(ask([row(start='', end='')])['verdict'], 'возможно видели, даты неизвестны')
        self.assertEqual(ask([row(start='', end='2026-03-05')])['verdict'], 'нет записи')
        self.assertEqual(ask([row(start='', end='2026-03-15')])['verdict'], 'возможно видели, даты неизвестны')
        self.assertEqual(ask([row(start='2026-03-15', end='')])['verdict'], 'возможно видели, даты неизвестны')
        self.assertEqual(ask([row(start='2026-03-25', end='')])['verdict'], 'нет записи')
    def test_empty(self): self.assertEqual(ask([])['verdict'], 'нет записи')
    def test_all_coins(self): self.assertEqual(ask([row('*')], 'FIGHTUSDT')['verdict'], 'видели')
    def test_names(self):
        for s in ('BTC', 'btcusdt', 'BTC/USDT', 'BTCUSDT.P', 'BTC-USDT'): self.assertEqual(ask([row()], s)['verdict'], 'видели', s)
        for have, want in (('1000PEPE', 'PEPEUSDT'), ('PEPE', '1000PEPEUSDT'), ('BABYDOGE', '1MBABYDOGEUSDT'), ('PERP', 'PERPUSDT'), ('RLUSD', 'RLUSDUSDT'), ('USDC', 'USDCUSDT'), ('1INCH', '1INCHUSDT'), ('1M', '1MUSDT'), ('USDC', 'USDC'), ('USDT', 'USDT'), ('BTC', 'BTCUSDC'), ('42', '42USDT')):
            self.assertEqual(ask([row(have)], want)['verdict'], 'видели', want)
        self.assertEqual(ask([row('1INCH')], 'INCHUSDT')['verdict'], 'видели другую монету за это время')
        with self.assertRaises(ValueError): ask([row()], 'BTCUSD')
        self.assertEqual([seen.plain(x) for x in ('1M', '1000', '1000PEPE', '42')], ['1M', '1000', 'PEPE', '42'])
    def test_refuse(self):
        for a, b in (('2026-03-20', '2026-03-10'), ('2026-03-10', '2026-03-10'), ('10.03.2026', '2026-03-20'), ('2026-02-30', '2026-03-20')):
            with self.assertRaises(ValueError): ask([row()], a=a, b=b)
        with self.assertRaises(ValueError): ask([row()], 'монета')

class Rules(unittest.TestCase):
    def test_utc(self): self.assertEqual(seen.when('2026-01-01').timestamp(), 1767225600)
    def test_never_clean(self):
        for rows in ([], [row()], [row('ETH')], [row(start='', end='')]):
            r = ask(rows, a='2020-01-01', b='2020-02-01'); self.assertIs(r['clean'], False)
            self.assertIn('Чистота не доказана', seen.report('BTC', '2020-01-01', '2020-02-01', r))
    def test_future(self):
        self.assertEqual(ask([], a='2027-01-01', b='2027-02-01')['verdict'], 'ещё не наступило')
        r = ask([], a='2026-12-31', b='2027-02-01')
        self.assertEqual((r['verdict'], r['future']), ('нет записи', True))
        self.assertIn('Часть окна позже', seen.report('BTC', '2026-12-31', '2027-02-01', r))
        self.assertFalse(ask([], a='2026-12-30', b='2027-01-01')['future'])
    def test_strongest_first(self):
        r = ask([row(level='качество', id='Q'), row(level='исход', id='O'), row(level='цена', id='P')])
        self.assertEqual([x[0]['id'] for x in r['seen']], ['O', 'P', 'Q'])
        self.assertEqual(r['level'], 'исход'); self.assertIn('видели · исход', seen.report('BTC', '2026-03-10', '2026-03-20', r))
        self.assertEqual(ask([row(level='качество')])['level'], 'качество'); self.assertIsNone(ask([row('ETH')])['level'])
    def test_order(self):
        rows = [row(start='2026-01-20', end='2026-03-01'), row('ETH'), row(start='', end='')]
        self.assertEqual(ask(rows)['verdict'], 'видели соседнее')
        self.assertEqual(ask(rows + [row()])['verdict'], 'видели')
        self.assertEqual(ask(rows[1:])['verdict'], 'возможно видели, даты неизвестны')
    def test_nearest(self):
        rows = [row(start='2026-01-01', end='2026-01-05', id='F'), row(start='2026-03-22', end='2026-03-25', id='N')]
        self.assertEqual([(x[0]['id'], x[1]) for x in ask(rows)['near']], [('N', 2), ('F', 64)])
    def test_overlap(self):
        rows = [row('BTC ETH', id='A'), row('ETH SOL', '2026-03-15', '2026-05-01', id='B'), row('BTC', '2026-04-11', '2026-05-01', id='C'), row('*', id='D')]
        o = seen.overlap(rows, 'A', 'B'); self.assertEqual((o['coins'], o['start'], o['end']), (['ETH'], seen.when('2026-03-15'), seen.when('2026-04-01')))
        o = seen.overlap(rows, 'A', 'C'); self.assertEqual((o['start'], o['gap']), (None, 10))
        self.assertEqual(seen.overlap(rows, 'D', 'B')['coins'], ['ETH', 'SOL'])
        self.assertEqual(seen.overlap(rows, 'B', 'D')['coins'], ['ETH', 'SOL'])

    def test_map_edges(self):
        m = seen.month_map([row(start='2025-12-31T12:00', end='2026-01-01')], 'BTC')
        self.assertEqual((m[2025], m[2026]), ('·' * 11 + 'И', '·' * 12))
    def test_map(self):
        rows = [row(start='2026-03-31T23:59', end='2026-05-01'), row(start='2026-06-01', end='2026-12-31', level='цена'), row(start='2026-05-10', end='2026-05-11', level='качество'), row(start='', end='', id='V')]
        m = seen.month_map(rows, 'BTC'); self.assertEqual((list(m)[0], list(m)[-1]), (2020, 2026))
        self.assertEqual((m[2025], m[2026]), ('·' * 12, '··ИИкЦЦЦЦЦЦЦ'))

class File(unittest.TestCase):
    def load(self, *rows):
        with tempfile.TemporaryDirectory() as d:
            p, l = Path(d) / 'r.csv', Path(d) / 'l.json'; l.write_text('{"m":["AAA"]}')
            with open(p, 'w', encoding='utf8', newline='') as f:
                w = csv.writer(f); w.writerow('id who symbols series start end level role purpose source note'.split()); w.writerows(rows)
            return seen.load(p, l)
    def good(self, **k): return list({**dict(id='A', who='', symbols='BTC', series='', start='2026-01-01', end='2026-02-01', level='исход', role='', purpose='', source='док', note=''), **k}.values())
    def test_bad_rows(self):
        self.assertEqual(self.load(self.good(symbols='@m'))[0]['coins'], {'AAA'})
        for k in (dict(level='чисто'), dict(source=''), dict(symbols=''), dict(end='2026-01-01'), dict(end='2025-01-01'), dict(start='01.01.2026')):
            with self.assertRaises(ValueError, msg=k): self.load(self.good(**k))
        with self.assertRaises(ValueError): self.load(self.good(), self.good())
    def test_registry(self):
        rows = seen.load(); self.assertGreater(len(rows), 50)
        for r in rows:
            if r['b']: self.assertLessEqual(r['b'], seen.when(seen.ASOF), r['id'])
        for c in ('BTC', 'ETH', 'SOL', 'XRP', 'LINK', 'DOGE'):
            for m in ('2025-01-01', '2025-03-01'):
                self.assertEqual(seen.ask(rows, c, m, m[:8] + '10')['verdict'], 'видели')
            r = seen.ask(rows, c, '2026-07-01', '2026-12-01')
            self.assertEqual((r['verdict'], r['seen'][0][0]['level']), ('видели', 'исход'), c)

if __name__ == '__main__': unittest.main()
