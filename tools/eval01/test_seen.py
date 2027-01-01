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
    def test_other_coin_nearby(self): self.assertEqual(ask([row('ETH', '2026-03-21')])['near'], [])
    def test_no_record(self): self.assertEqual(ask([row('ETH')], a='2023-01-01', b='2023-02-01')['verdict'], 'нет записи')
    def test_unknown_dates(self):
        self.assertEqual(ask([row(start='', end='')])['verdict'], 'возможно видели, даты неизвестны')
        r = ask([row(start='', end='2026-03-05')]); self.assertEqual((r['verdict'], r['near'][0][1]), ('видели соседнее', 5))
        self.assertIn('граница неизвестна', seen.report('BTC', '2026-03-10', '2026-03-20', r))
        self.assertEqual(ask([row(start='', end='2026-03-15')])['verdict'], 'возможно видели, даты неизвестны')
        self.assertEqual(ask([row(start='2026-03-15', end='')])['verdict'], 'возможно видели, даты неизвестны')
        self.assertEqual(ask([row(start='2026-03-25', end='')])['near'][0][1], 5)
    def test_empty(self): self.assertEqual(ask([])['verdict'], 'нет записи')
    def test_all_coins(self): self.assertEqual(ask([row('*')], 'FIGHTUSDT')['verdict'], 'видели')
    def test_names(self):
        for s in ('BTC', 'btcusdt', 'BTC/USDT', 'BTCUSDT.P', 'BTC-USDT'): self.assertEqual(ask([row()], s)['verdict'], 'видели', s)
        for have, want in (('1000PEPE', 'PEPEUSDT'), ('PEPE', '1000PEPEUSDT'), ('BABYDOGE', '1MBABYDOGEUSDT'), ('PERP', 'PERPUSDT'), ('RLUSD', 'RLUSDUSDT'), ('USDC', 'USDCUSDT'), ('1INCH', '1INCHUSDT'), ('1M', '1MUSDT'), ('USDC', 'USDC'), ('USDT', 'USDT'), ('BTC', 'BTCUSDC'), ('42', '42USDT')):
            self.assertEqual(ask([row(have)], want)['verdict'], 'видели', want)
        self.assertEqual(ask([row('1INCH')], 'INCHUSDT')['verdict'], 'видели другую монету за это время')
        with self.assertRaises(ValueError): ask([row()], 'BTCUSD')
        self.assertEqual([seen.plain(x) for x in ('1M', '1000', '1000PEPE', '42', '1000X', 'MATIC', '1000LUNC', 'LUNA')], ['1M', '1000', 'PEPE', '42', 'X', 'POL', 'LUNC', 'LUNA'])
    def test_identity(self):
        say = lambda have, want: ask([row(have)], want)['verdict'] == 'видели'
        for a, b in (('FTM', 'S'), ('EOS', 'A'), ('KLAY', 'KAIA'), ('GAL', 'G'), ('TOMO', 'VIC'), ('MKR', 'SKY'), ('BNX', 'FORM'), ('DAR', 'D'), ('OMNI', 'NOM'), ('OM', 'MANTRA'), ('FXS', 'FRAX'),
                     ('COCOS', 'COMBO'), ('AGIX', 'FET'), ('OCEAN', 'FET'), ('NU', 'T'), ('KEEP', 'T'), ('LEND', 'AAVE'), ('BTT', '1000BTTC'), ('POLY', 'POLYX'), ('DODO', 'DODOX'), ('RAY', 'RAYSOL'), ('RNDR', 'RENDER'), ('MATIC', 'POL'),
                     ('LUNA', '1000LUNC'), ('LUNA', 'LUNA2'), ('CAT', '1000CAT'), ('1000000BOB', '1000000BOB')):
            self.assertTrue(say(a, b + 'USDT'), (a, b)); self.assertTrue(say(b, a + 'USDT'), (b, a))
        for a, b in (('BOB', '1000000BOB'), ('LUNC', 'LUNA2'), ('NEIRO', 'NEIROETH'), ('BEAM', 'BEAMX'), ('LUNA', 'S')):
            self.assertFalse(say(a, b), (a, b)); self.assertFalse(say(b, a), (b, a))
        self.assertEqual(seen.overlap([row('LUNA', id='A'), row('LUNC BTC', id='B')], 'A', 'B')['coins'], ['LUNA', 'LUNC'])
        self.assertEqual(seen.overlap([row('BOB', id='A'), row('1000000BOB', id='B')], 'A', 'B')['coins'], [])
        self.assertTrue(ask([row('LUNA')], 'LUNC')['named'])
        for s in ('NEIROETH', 'PUMPBTC'): self.assertFalse(ask([row('NEIRO PUMP')], s)['named'])
        with self.assertRaises(ValueError): seen.plain('BTC,ETH')
        self.assertEqual([seen.coin(s) for s in ('RLUSD/USDT', 'BTC/USDC', 'BTC-USDC.P')], ['RLUSD', 'BTC', 'BTC'])
        for a, b in seen.RENAMED.items(): self.assertEqual(seen.plain(b), b, 'цепочка ' + a)
    def test_cross(self):
        for s in ('ETHBTC', 'ETHEUR'):
            with self.assertRaises(ValueError, msg=s): ask([row('ETH')], s)
        self.assertEqual(ask([row('ETH')], 'XXXBTC')['verdict'], 'видели другую монету за это время')
        self.assertEqual(ask([row('W')], 'WBTC')['verdict'], 'видели другую монету за это время')
        self.assertEqual(ask([row('ETH ETHBTC')], 'ETHBTC')['verdict'], 'видели')
    def test_refuse(self):
        for a, b in (('2026-03-20', '2026-03-10'), ('2026-03-10', '2026-03-10'), ('10.03.2026', '2026-03-20'), ('2026-02-30', '2026-03-20')):
            with self.assertRaises(ValueError): ask([row()], a=a, b=b)
        for s in ('монета', 'BTCUSD', 'BTCPERP', 'BTC/EUR', 'BTC-PERP', 'BTCUSDTUSDT', '--foo', '2025-01-01', '', 'USDT/', '/USDT', 'B/T/C/USDT', 'BTC//USDT', 'BTC-/USDT', 'BTC.P.P', 'BTC/', 'USDT/BTC'):
            with self.assertRaises(ValueError, msg=s): ask([row()], s)

class Rules(unittest.TestCase):
    def test_utc(self): self.assertEqual(seen.when('2026-01-01').timestamp(), 1767225600)
    def test_never_clean(self):
        for rows in ([], [row()], [row('ETH')], [row(start='', end='')]):
            r = ask(rows, a='2020-01-01', b='2020-02-01'); self.assertIs(r['clean'], False)
            self.assertIn('Чистота не доказана', seen.report('BTC', '2020-01-01', '2020-02-01', r))
    def test_future(self):
        f = lambda rows, now='2026-12-31', a='2027-01-01': seen.ask(rows, 'BTC', a, '2027-02-01', '2027-01-01', now)
        self.assertEqual(f([])['verdict'], 'ещё не наступило')
        self.assertEqual((f([], '2027-01-05')['verdict'], f([], '2027-01-05', '2027-01-05')['verdict']), ('реестр устарел', 'ещё не наступило'))
        self.assertIn('Дополни реестр', seen.report('BTC', '2027-01-01', '2027-02-01', f([], '2027-01-05')))
        self.assertEqual(f([row(start='2027-01-05', end='2027-01-20')])['verdict'], 'видели')
        r = f([row(start='2026-12-20', end='2026-12-31'), row(start='2026-12-26', end='', id='V')])
        self.assertEqual((r['verdict'], sorted(x[1] for x in r['near'])), ('ещё не наступило', [0, 1]))
        self.assertIn('в 1.0 дн.', seen.report('BTC', '2027-01-01', '2027-02-01', r))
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
        rows = [row(start='', end=''), row('ETH'), row(start='2026-01-20', end='2026-03-01')]
        self.assertEqual(ask(rows)['verdict'], 'возможно видели, даты неизвестны')
        self.assertEqual(ask(rows[1:])['verdict'], 'видели соседнее')
        self.assertEqual(ask(rows + [row()])['verdict'], 'видели')
        self.assertEqual(ask([row('ETH', start='', end='')])['verdict'], 'нет записи')
    def test_report(self):
        text = lambda rows, s='BTC', a='2026-03-10', b='2026-03-20': seen.report(s, a, b, ask(rows, s, a, b))
        self.assertIn('Проверь написание', text([row(), row('*')], 'BTTC')); self.assertNotIn('Проверь написание', text([row()]))
        self.assertIn('и ещё 3', text([row(start='', end='', id=str(i)) for i in range(12)]))
        self.assertNotIn('и ещё', text([row(start='', end='', id=str(i)) for i in range(9)]))
        self.assertIn('в 29.9 дн.', text([row()], a='2026-04-30T23:59', b='2026-05-10'))
    def test_nearest(self):
        rows = [row(start='2026-01-01', end='2026-01-05', id='F'), row(start='2026-03-22', end='2026-03-25', id='N')]
        self.assertEqual([(x[0]['id'], x[1]) for x in ask(rows)['near']], [('N', 2), ('F', 64)])
    def test_overlap(self):
        rows = [row('BTC ETH', id='A'), row('ETH SOL', '2026-03-15', '2026-05-01', id='B'), row('BTC', '2026-04-11', '2026-05-01', id='C'), row('*', id='D')]
        o = seen.overlap(rows, 'A', 'B'); self.assertEqual((o['coins'], o['start'], o['end']), (['ETH'], seen.when('2026-03-15'), seen.when('2026-04-01')))
        rows += [row(start='2026-03-20', end='', id='E'), row(start='', end='2026-01-01', id='F')]
        self.assertTrue(seen.overlap(rows, 'A', 'E')['maybe']); self.assertTrue(seen.overlap(rows, 'E', 'A')['maybe'])
        for x in (('F', 'A'), ('A', 'F')): self.assertEqual((seen.overlap(rows, *x)['maybe'], seen.overlap(rows, *x)['gap']), (False, 59))
        rows.append(row(start='2026-04-01', end='2026-04-02', id='G')); self.assertEqual((seen.overlap(rows, 'A', 'G')['gap'], seen.overlap(rows, 'G', 'A')['start']), (0, None))
        with self.assertRaises(ValueError): seen.overlap(rows, 'A', 'нет')
        o = seen.overlap(rows, 'A', 'C'); self.assertEqual((o['start'], o['gap']), (None, 10))
        self.assertEqual(seen.overlap(rows, 'D', 'B')['coins'], ['ETH', 'SOL'])
        self.assertEqual(seen.overlap(rows, 'B', 'D')['coins'], ['ETH', 'SOL'])

    def test_map_edges(self):
        m = seen.month_map([row(start='2025-12-31T12:00', end='2026-01-01')], 'BTC')
        self.assertEqual((m[2025], m[2026]), ('·' * 11 + 'И', '·' * 12))
    def test_map(self):
        rows = [row(start='2026-03-31T23:59', end='2026-05-01'), row(start='2026-06-01', end='2026-12-31', level='цена'), row(start='2026-05-10', end='2026-05-11', level='качество'), row(start='', end='', id='V')]
        m = seen.month_map(rows, 'BTC'); self.assertEqual((list(m)[0], list(m)[-1]), (2020, 2026))
        self.assertEqual(seen.month_map([row(level='неизвестно')], 'BTC')[2026], '··?·········')
        self.assertEqual(list(seen.month_map([row(start='2018-05-01')], 'BTC'))[0], 2018)
        self.assertEqual((m[2025], m[2026]), ('·' * 12, '··ИИкЦЦЦЦЦЦЦ'))

class File(unittest.TestCase):
    def load(self, *rows):
        with tempfile.TemporaryDirectory() as d:
            p, l = Path(d) / 'r.csv', Path(d) / 'l.json'; l.write_text('{"m":["AAA"],"e":[],"s":"BTC"}')
            with open(p, 'w', encoding='utf8', newline='') as f:
                w = csv.writer(f); w.writerow('id who symbols series start end level role purpose source note'.split()); w.writerows(rows)
            return seen.load(p, l)
    def good(self, **k): return list({**dict(id='A', who='', symbols='BTC', series='', start='2026-01-01', end='2026-02-01', level='исход', role='', purpose='', source='док', note=''), **k}.values())
    def test_bad_rows(self):
        self.assertEqual(self.load(self.good(symbols='@m'))[0]['coins'], {'AAA'})
        for k in (dict(level='чисто'), dict(source=''), dict(symbols=''), dict(end='2026-01-01'), dict(end='2025-01-01'), dict(start='01.01.2026'), dict(symbols=' '), dict(symbols='@e'), dict(symbols='@s'), dict(symbols='@нет'), dict(symbols='BTCUSDT'), dict(symbols='BTCUSDC'), dict(source=' '), dict(end='2027-01-02'), dict(start='2027-01-02', end='')):
            with self.assertRaises(ValueError, msg=k): self.load(self.good(**k))
        with self.assertRaises(ValueError): self.load(self.good(), self.good())
    def test_registry(self):
        rows = seen.load(); self.assertGreater(len(rows), 50)
        say = lambda *a: seen.report(*a, seen.ask(rows, *a))
        self.assertIn('НЕ ОТКРЫВАТЬ: закрыто до экзамена, L2-EXAM', say('APTUSDT', '2023-08-01', '2023-09-01')); self.assertNotIn('НЕ ОТКРЫВАТЬ', say('APTUSDT', '2024-06-01', '2024-07-01'))
        # Экзамены урока 1 против знакомых монет: те же монеты под прежним именем, IDENTITY.md.
        for x, want in (('L1-81', 'FET FORM KAIA S SKY T'), ('L1-82', 'A FET FRAX MANTRA NOM')):
            for y in ('L1-USED', 'L1-KNOWN25'): self.assertEqual(seen.overlap(rows, x, y)['coins'], want.split(), (x, y))
        for r in rows:
            if r['b']: self.assertLessEqual(r['b'], seen.when(seen.ASOF), r['id'])
        for c in ('BTC', 'ETH', 'SOL', 'XRP', 'LINK', 'DOGE'):
            for m in ('2025-01-01', '2025-03-01'):
                self.assertEqual(seen.ask(rows, c, m, m[:8] + '10')['verdict'], 'видели')
            r = seen.ask(rows, c, '2026-07-01', '2026-12-01')
            self.assertEqual((r['verdict'], r['seen'][0][0]['level']), ('видели', 'исход'), c)

if __name__ == '__main__': unittest.main()
