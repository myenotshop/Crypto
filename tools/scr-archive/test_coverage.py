"""Сквозная проверка на искусственном рынке с известным ответом: без эффекта и с заложенным. Около 20 секунд."""
import concurrent.futures as cf, contextlib, csv, io, json, math, pathlib, random, sys, tempfile, unittest, zipfile
import coverage, sel

def market(root, effect, seed):
    rnd = random.Random(seed); listed = []
    for d in sel.DAYS:
        for c in range(24):
            s = f'C{c:02d}USDT'; p, boost, sgn, rows, start = 100.0, 0, 0, [], sel.ms(sel.prev_day(d))
            for i in range(576):
                spike = rnd.random() < .004; sig = .0022 * (2.2 if boost > 0 else 1)
                o = p; step = rnd.gauss(0, sig) + (.0006 * sgn if boost > 0 and effect == 'сторона' else 0)
                if spike: step = rnd.choice((-1, 1)) * .012
                p = o * math.exp(step); h, l = max(o, p) * (1 + sig / 4), min(o, p) * (1 - sig / 4); boost -= 1
                if spike and effect: boost, sgn = 73, 1 if step > 0 else -1
                rows.append(f'{start + i * sel.STEP},{o!r},{h!r},{l!r},{p!r},1,0,{2e6 if spike else 2e5 * rnd.uniform(.9, 1.1)!r},1,1,1,0')
            for k, x in enumerate((sel.prev_day(d), d)):
                with zipfile.ZipFile(root / f'{s}-5m-{x}.zip', 'w') as z: z.writestr('a.csv', 'open_time,open\n' + '\n'.join(rows[288 * k:288 * k + 288]))
            listed.append((d, s, 'PERPETUAL', 1))
    with open(root / 'listed.csv', 'w', encoding='utf8', newline='') as f: csv.writer(f, delimiter=';').writerows([('day', 'symbol', 'contract', 'loaded')] + listed)

def run(effect):
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t); market(t, effect, 7); sys.argv = ['', str(t), str(t / 'out')]
        with contextlib.redirect_stdout(io.StringIO()): coverage.main()
        return json.loads((t / 'out/summary.json').read_text('utf8'))

class T(unittest.TestCase):
    def test_known_answers(self):
        with cf.ProcessPoolExecutor(3) as ex: none, vol, side = ex.map(run, ('', 'размах', 'сторона'))
        a = none['сверх волатильности']['РАЗНИЦА, п.п.']; self.assertLess(a[1][0], 0.5); self.assertGreater(a[1][1], -0.5); self.assertFalse(none['ответ по протоколу']['добавляет к волатильности'])
        self.assertTrue(vol['ответ по протоколу']['добавляет к волатильности']); self.assertFalse(vol['ответ по протоколу']['сторона есть'])
        self.assertTrue(side['ответ по протоколу']['сторона есть'])
        for x in (none, vol, side): print(x['сверх волатильности']['РАЗНИЦА, п.п.'], x['сторона']['средний итог 6 ч после 0,14 %, %'], x['сверх волатильности']['независимых сигналов'], file=sys.stderr)

if __name__ == '__main__': unittest.main()
