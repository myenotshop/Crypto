import json, pathlib, tempfile, unittest
import restore as R

class T(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = pathlib.Path(t.name); s = self.s = self.d / 'исходник с пробелом'
        (s / 'срезы').mkdir(parents=True); (s / 'личное').mkdir()
        rec = [{'key': 1, 'T': 300000, 'active': ['BTCUSDT']}, {'key': 2, 'T': 900000, 'active': []}, {'at': 3, 'kind': 'error'}]   # граница 600000 пропущена
        (s / 'срезы/день.ndjson').write_bytes('\n'.join(json.dumps(r) for r in rec).encode() + b'\n{"key": 4, "T"')              # обрыв последней строки
        (s / 'журнал.json').write_text(json.dumps({'ideas': [{'id': 'ETH', 'state': 'open'}, {'id': 'BTC', 'state': 'closed'}], 'заметка': 'проверить уровень', 'избранное': ['ETHUSDT']}, ensure_ascii=False), 'utf8')
        (s / 'пусто.txt').touch(); (s / 'личное/секрет.txt').write_text('нет'); self.c, self.n = self.d / 'копия', self.d / 'новое место'
    def test_round_trip(self):
        self.assertEqual(R.make(self.s, self.c, ['личное']), []); self.assertEqual(R.restore(self.c, self.n), [])
        self.assertFalse((self.n / 'личное').exists()); self.assertEqual((self.n / 'журнал.json').read_bytes(), (self.s / 'журнал.json').read_bytes())
        d = R.describe(self.n)['срезы/день.ndjson']['данные']; self.assertEqual((d['записей'], d['испорчено'], d['ключей'], d['от'], d['до']), (3, 1, 3, 1, 3))
    def test_never_overwrites(self):
        R.make(self.s, self.c)
        for f in (lambda: R.make(self.s, self.c), lambda: R.restore(self.c, self.s), lambda: R.make(self.s, self.s / 'внутри')):
            with self.assertRaises(SystemExit): f()
        self.assertEqual(R.problems(self.c), []); self.assertFalse((self.s / 'внутри').exists())
    def test_damage_is_refused(self):
        for hit in (lambda c: (c / 'журнал.json').write_text('{}'), lambda c: (c / 'пусто.txt').unlink(), lambda c: (c / 'чужое.txt').touch(),
                    lambda c: (c / R.LIST).write_text('{"формат":'), lambda c: (c / R.LIST).write_text('{"формат":"RESTORE/9","файлы":{}}'), lambda c: (c / R.LIST).unlink()):
            c = self.d / f'к{id(hit)}'; R.make(self.s, c); hit(c); self.assertTrue(R.problems(c))
            with self.assertRaises(SystemExit): R.restore(c, self.n)
            self.assertFalse(self.n.exists())
    def test_reserved_input(self):
        (self.s / R.LIST).write_text('original', encoding='utf8')
        with self.assertRaises(SystemExit): R.make(self.s, self.c)
        self.assertFalse(self.c.exists())
    def test_missing_or_empty(self):
        for src in (self.n, self.s / 'пусто.txt',self.s):
            with self.assertRaises(SystemExit): R.make(src,self.c,['срезы','личное','журнал.json','пусто.txt'])
            self.assertFalse(self.c.exists())
    def test_wrong_version_and_type(self):
        R.make(self.s, self.c)
        m=json.loads((self.c / R.LIST).read_text('utf8'))
        for bad in (dict(m,формат='RESTORE/9'),dict(m,файлы=[]),dict(m,файлы=None)):
            (self.c / R.LIST).write_text(json.dumps(bad),'utf8')
            with self.assertRaises(SystemExit): R.restore(self.c,self.n)
            self.assertFalse(self.n.exists())
    def test_nested_destination(self):
        R.make(self.s, self.c)
        with self.assertRaises(SystemExit): R.restore(self.c, self.c / 'inside')
        self.assertEqual(R.problems(self.c),[])
    def test_same_key_conflict_visible(self):
        f = self.s / 'срезы/конфликт.ndjson'; f.write_text('{"key":1,"a":1}\n{"key":1,"a":2}\n{"key":2,"a":1}\n{"key":2,"a":1}\n'); d = R.ndjson(f); self.assertEqual((d['записей'], d['ключей'], d['конфликтов']), (4, 2, 1))

if __name__ == '__main__': unittest.main()
