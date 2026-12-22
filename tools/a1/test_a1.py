import collections, json, pathlib, random, unittest
from decimal import Decimal as D
import detector as A, oracle

DAY = 1_746_576_000_000                                 # 2025-05-07 00:00 UTC, условная дата: цены искусственные
at = lambda s, day=0: DAY + day * 86_400_000 + (int(s[:2]) * 60 + int(s[3:])) * 60_000
hhmm = lambda T: f'{(T - DAY) // 3_600_000:02d}:{(T - DAY) // 60_000 % 60:02d}'

def split(t, o, h, l, c):
    """H1 с заданными ценами → четыре M15 с той же суммой."""
    a, b = (l, h) if c >= o else (h, l); x = [o, a, b, c, c]
    v = [(x[i], max(x[i], x[i + 1]), min(x[i], x[i + 1]), x[i + 1]) for i in range(4)]
    return {t + i * A.M15: p for i, p in enumerate(v)}

def base():
    """Лонг: зона H4 90–95, свип 09:00–10:00, FVG M15 100–101 к 10:45, CHoCH в 14:00, реакция в 14:30."""
    m, prev = {}, -86_400_000 + DAY
    for i in range(12): m |= split(prev + i * A.H1, 89, 90, 88, 89)                                       # фон
    for i in range(4): m |= split(prev + (12 + i) * A.H1, 89, 90, 88, 89)                                 # H4 A, high 90
    for i, p in enumerate([(89, 92, 89, 92), (92, 95, 91, 95), (95, 98, 94, 98), (98, 100, 97, 100)]): m |= split(prev + (16 + i) * A.H1, *p)
    for i, p in enumerate([(100, 102, 95, 100), (100, 102, 98, 101), (101, 102, 99, 100), (100, 102, 99, 101)]): m |= split(prev + (20 + i) * A.H1, *p)
    for i, p in enumerate([('101', '101.5', '99', '100'), ('100', '101', '98.5', '100.5'), ('100.5', '102', '99', '101.5'), ('101.5', '102.5', '100', '102'),
                           ('102', '103', '101', '102'), ('102', '102.5', '98', '99'), ('99', '100', '96', '97'), ('97', '100', '97', '99'), ('99', '100', '97.5', '98.5'),
                           ('98.5', '99', '94', '97')]): m |= split(DAY + i * A.H1, *map(D, p))
    put(m, '10:00', '97', '100', '97', '100'); put(m, '10:15', '100', '101.5', '100', '101.5'); put(m, '10:30', '101.5', '102.4', '101', '102'); put(m, '10:45', '102', '102.5', '101.4', '102')
    for t in range(at('11:00'), at('13:45'), A.M15): m[t] = tuple(map(D, ('102', '102.9', '101.4', '102')))
    put(m, '13:45', '102', '103.6', '101.6', '103.5'); put(m, '14:00', '103.5', '103.6', '101.3', '102'); put(m, '14:15', '102', '102.2', '100.8', '101.2')
    return m

def put(m, t, *p): m[at(t)] = tuple(map(D, p))
def fill(m, a, b, *p):
    for t in range(at(a), at(b), A.M15): m[t] = tuple(map(D, p))
def cut(m, t): return {k: v for k, v in m.items() if k < at(t)}
def bars(m, k=None):
    f = (lambda p: p) if k is None else (lambda p: (k - p[0], k - p[2], k - p[1], k - p[3]))              # зеркало: k − цена
    return [A.bar(t, *f(tuple(map(D, m[t])))) for t in sorted(m)]
def run(m, k=None): return A.detect('T', bars(m, k))
def brief(ev): return [(e['kind'], hhmm(e['T']), e.get('reason')) for e in ev]
def flat(ev): return [(e['kind'], e['side'], e['T'], e['key'][2], e['key'][3], e.get('reason')) for e in ev]

class Examples(unittest.TestCase):
    def both(self, m, want):
        """Каждый пример проверяется как лонг, зеркально как шорт и вторым расчётом."""
        for k, side in ((None, 'long'), (D(200), 'short')):
            ev = [e for e in run(m, k) if e['side'] == side]; self.assertEqual(brief(ev), want, side)
            self.assertEqual(sorted(flat(run(m, k)), key=repr), sorted(oracle.find(bars(m, k), 'long') + oracle.find(bars(m, k), 'short'), key=repr))
    OK = [('sweep', '10:00', None), ('choch', '14:00', None)]
    def test_reaction(self):
        self.both(base(), self.OK + [('reaction', '14:30', None)])
        e = run(base())[-1]; self.assertEqual((e['zone']['low'], e['zone']['high'], e['fvg']['low'], e['fvg']['high'], e['sweep_extreme'], e['choch_level']), (90, 95, 100, 101, 94, 103))
        self.assertEqual((hhmm(e['fvg']['made']), hhmm(e['choch_T']), hhmm(e['key'][3])), ('10:45', '14:00', '09:00'))
        s = run(base(), D(200))[-1]; self.assertEqual((s['zone']['low'], s['zone']['high'], s['fvg']['low'], s['fvg']['high'], s['sweep_extreme'], s['choch_level']), (105, 110, 99, 100, 106, 97))
    def test_agreed_example_zone_spent_before_choch(self):
        m = base(); put(m, '11:00', '102', '102', '99.5', '99.7'); put(m, '11:15', '99.7', '102', '99.7', '101.5'); put(m, '11:30', '101.5', '102.9', '101', '102')
        self.both(m, [('sweep', '10:00', None), ('reject', '14:00', 'fvg_touched_before_choch')])
    def test_edge_touch_before_choch(self):
        m = base(); put(m, '12:00', '102', '102.9', '101', '102'); self.both(m, [('sweep', '10:00', None), ('reject', '14:00', 'fvg_touched_before_choch')])
        m = base(); put(m, '12:00', '102', '102.9', '101.01', '102'); self.both(m, self.OK + [('reaction', '14:30', None)])
    def test_touch_inside_choch_hour(self):                 # касание последней M15, закрывшейся вместе с CHoCH
        m = base(); put(m, '13:45', '102', '103.6', '101', '103.5'); self.both(m, [('sweep', '10:00', None), ('reject', '14:00', 'fvg_touched_before_choch')])
    def test_retest_close(self):
        for close, want in (('101', ('reject', '14:30', 'retest_closed_inside')), ('99', ('reject', '14:30', 'retest_closed_inside')), ('101.01', ('reaction', '14:30', None))):
            m = base(); put(m, '14:15', '102', '102.2', '98.9', close); self.both(m, self.OK + [want])
    def test_retest_edge_and_jump(self):
        m = base(); put(m, '14:15', '102', '102.2', '101', '101.2'); self.both(m, self.OK + [('reaction', '14:30', None)])
        m = base(); put(m, '14:15', '99.9', '99.9', '99', '99.5'); self.both(m, self.OK + [('reject', '14:30', 'retest_jumped')])
    def test_only_first_touch(self):
        m = base(); put(m, '14:15', '102', '102.2', '100.8', '100.9'); put(m, '14:30', '100.9', '102', '100.8', '101.5'); self.both(m, self.OK + [('reject', '14:30', 'retest_closed_inside')])
    def test_retest_limit_16(self):
        m = base(); fill(m, '14:15', '17:45', '102', '103', '101.3', '102'); put(m, '17:45', '102', '102.2', '100.8', '101.2'); self.both(m, self.OK + [('reaction', '18:00', None)])
        put(m, '17:45', '102', '103', '101.3', '102'); put(m, '18:00', '102', '102.2', '100.8', '101.2'); self.both(m, self.OK + [('reject', '18:00', 'retest_timeout')])
    def test_choch_limit_12(self):
        for last, want in (('21:45', [('sweep', '10:00', None), ('choch', '22:00', None)]), ('22:45', [('sweep', '10:00', None), ('reject', '22:00', 'choch_timeout')])):
            m = cut(base(), '13:45'); fill(m, '13:45', last, '102', '102.9', '101.4', '102'); put(m, last, '102', '103.6', '101.6', '103.5'); self.both(m, want)
    def test_choch_needs_strict_close(self):
        m = cut(base(), '14:00'); put(m, '13:45', '102', '103.6', '101.6', '103'); self.both(m, [('sweep', '10:00', None)])
    def test_no_fvg(self):
        m = base(); put(m, '10:30', '101.5', '102.4', '100', '102'); self.both(m, [('sweep', '10:00', None), ('reject', '14:00', 'no_fvg')])
    def test_fvg_must_lie_after_sweep(self):                # первая свеча тройки принадлежит часу свипа
        m = base(); put(m, '10:00', '97', '101', '97', '100'); put(m, '09:45', '95', '97', '95', '97')
        put(m, '10:15', '100', '101.5', '98', '101.5'); self.both(m, [('sweep', '10:00', None), ('reject', '14:00', 'no_fvg')])
    def test_last_fvg_no_fallback(self):                    # вторая, более поздняя зона тронута; ранняя 100–101 цела, но на неё не переключаемся
        m = base(); put(m, '12:00', '102', '102', '101.4', '101.5'); put(m, '12:15', '101.5', '102.6', '101.5', '102.6'); put(m, '12:30', '102.6', '102.9', '102.3', '102.5')
        self.both(m, [('sweep', '10:00', None), ('reject', '14:00', 'fvg_touched_before_choch')])
    def test_sweep_rules(self):
        for l, c, why in (('96', '97', 'no_sweep'), ('94', '96', 'no_sweep'), ('95.01', '97', None), ('95', '97', 'ok')):
            m = cut(base(), '09:00') | split(at('09:00'), *map(D, ('98.5', '99', l, c)))
            self.both(m, [] if why is None or l == '96' else [('sweep', '10:00', None)] if why == 'ok' else [('reject', '10:00', why)])
    def test_zone_jump(self):
        m = cut(base(), '09:00') | split(at('09:00'), *map(D, ('89', '89.5', '88', '89'))); self.both(m, [('reject', '10:00', 'zone_jumped')])
    def test_swing_needs_closed_right_bar(self):            # минимум 08:00–09:00 к началу свипа ещё не подтверждён
        m = cut(base(), '08:00') | split(at('08:00'), *map(D, ('99', '100', '95.5', '98.5'))) | split(at('09:00'), *map(D, ('98.5', '99', '94', '95.8')))
        self.both(m, [('reject', '10:00', 'no_sweep')])
    def test_cancel_by_h1(self):
        m = cut(base(), '11:00') | split(at('11:00'), *map(D, ('102', '102', '93', '93.9'))); self.both(m, [('sweep', '10:00', None), ('reject', '12:00', 'h1_close_beyond_sweep')])
        m = cut(base(), '11:00') | split(at('11:00'), *map(D, ('102', '102', '93', '94'))); self.both(m, [('sweep', '10:00', None)])
    def test_cancel_wins_same_moment(self):                 # в 16:00 реакция M15 и закрытие H1 ниже минимума свипа совпасть не могут; проверяем H4 против CHoCH
        d = A.Side('long', 'T'); z = A.Zone(D(110), D(120), 0); d.ideas = [{'zone': z, 'low': D(90), 'level': D(100), 'choch': None, 'fvg': None, 'left': 5, 'sweep_end': 0, 'key': ()}]
        h1, h4 = A.bar(0, 100, 105, 99, 104, A.H1), A.bar(0, 100, 105, 99, 104, A.H4); e = d.step(A.bar(0, 100, 105, 99, 104), h1, h4)
        self.assertEqual([(x['kind'], x.get('reason')) for x in e], [('reject', 'h4_close_beyond_zone')])
    def test_deep_sweep_h4_cancel(self):                    # свип ниже всей зоны: H1 ещё выше своего минимума, но H4 закрылась ниже зоны 90–95
        m = cut(base(), '09:00') | split(at('09:00'), *map(D, ('98.5', '99', '80', '97'))) | split(at('10:00'), *map(D, ('97', '98', '88', '89.5'))) | split(at('11:00'), *map(D, ('89.5', '91', '88', '89.9')))
        self.both(m, [('sweep', '10:00', None), ('reject', '12:00', 'h4_close_beyond_zone')])
        m |= split(at('11:00'), *map(D, ('89.5', '91', '88', '90'))); self.both(m, [('sweep', '10:00', None)])
    def test_sweep_and_h4_close_together(self):             # свип в последнем часе H4, сама H4 закрылась ниже зоны: возврат за минимум H1 есть, но отмена первая
        d = A.Side('long', 'T'); d.zones = [A.Zone(D(98), D(99), 0)]; b = [A.bar(i * A.H1, *p, A.H1) for i, p in enumerate([(100, 103, 99, 100), (100, 102, 96, 100), (100, 104, 98, 100), (100, 102, 99, 100)])]
        h = A.bar(4 * A.H1, 100, 101, 95, 97, A.H1); lo = d.sweep(h, A.bar(A.H4, 100, 104, 95, 97, A.H4), b); self.assertEqual([(e['kind'], e.get('reason')) for e in lo], [('reject', 'h4_close_beyond_zone')])
        d.zones = [A.Zone(D(98), D(99), 0)]; self.assertEqual([e['kind'] for e in d.sweep(h, None, b)], ['sweep'])
        d.zones = [A.Zone(D(98), D(99), 0)]; e = d.sweep(A.bar(4 * A.H1, 100, 101, 96, 97, A.H1), None, b); self.assertEqual(e[0]['reason'], 'no_sweep')      # ровно минимум H1 — не свип
    def test_equal_edges_make_no_zone(self):                # high первой H4 равен low третьей: зоны нет
        for top, want in ((95, []), (94, self.OK + [('reaction', '14:30', None)])):
            m = base() | split(DAY - 86_400_000 + 12 * A.H1, 89, top, 88, 89); self.both(m, want)
    def test_older_zone(self):                              # [Ч1] свежая 90–95 не тронута; старая, но более высокая зона при касании списывается молча
        d = A.Side('long', 'T'); d.zones = [A.Zone(D(98), D(99), 0), A.Zone(D(90), D(95), 1)]; self.assertEqual(d.sweep(A.bar(0, 100, 101, 97, 100, A.H1), None, []), []); self.assertEqual([z.made for z in d.zones], [1])
        d.zones = [A.Zone(D(90), D(95), 0), A.Zone(D(98), D(99), 1)]; e = d.sweep(A.bar(0, 100, 101, 97, 100, A.H1), None, []); self.assertEqual((e[0]['zone']['made'], e[0]['reason'], [z.made for z in d.zones]), (1, 'no_swing', [0]))
    def test_gap_drops_everything(self):
        m = base(); del m[at('12:00')]; ev = run(m); self.assertEqual(brief(ev), [('sweep', '10:00', None), ('reject', '12:15', 'data_gap')])
    def test_reset_boundary(self):
        d = A.Detector('T'); [d.feed(b) for b in bars(cut(base(), '12:00'))]; self.assertEqual(brief(d.reset(at('12:00'))), [('reject', '12:00', 'reset')]); self.assertEqual(d.reset(0), [])
    def test_bad_input(self):
        for f in (lambda: A.bar(0, 1.5, 2, 1, 1), lambda: A.bar(1, 1, 1, 1, 1), lambda: A.bar(0, 1, 1, 2, 1), lambda: A.bar(0, '0', 1, 0, 1), lambda: A.bar(0, 'NaN', 1, 1, 1)):
            with self.assertRaises((TypeError, ValueError)): f()
        d = A.Detector('T'); b = A.bar(0, 1, 1, 1, 1); d.feed(b)
        with self.assertRaises(ValueError): d.feed(b)
    def test_aggregate(self):
        m1 = [A.bar(i * 60_000, 10 + i, 12 + i, 9 + i, 11 + i, 60_000) for i in range(45)]; q = A.aggregate(m1, A.M15, 60_000)
        self.assertEqual([(b.t, b.o, b.h, b.l, b.c, b.end) for b in q][1], (A.M15, 25, 41, 24, 40, 2 * A.M15)); self.assertEqual(len(A.aggregate(m1[1:], A.M15, 60_000)), 2); self.assertEqual(len(A.aggregate(m1[:20] + m1[21:], A.M15, 60_000)), 2)

def cases():
    a, b, c, d = base(), base(), base(), cut(base(), '11:00')
    put(b, '11:00', '102', '102', '99.5', '99.7'); put(b, '11:15', '99.7', '102', '99.7', '101.5'); put(b, '11:30', '101.5', '102.9', '101', '102')
    put(c, '14:15', '102', '102.2', '100.8', '100.9'); d |= split(at('11:00'), *map(D, ('102', '102', '93', '93.9')))
    for name, m in (('реакция', a), ('зона отработана до CHoCH', b), ('закрытие внутри зоны', c), ('отмена по H1', d)):
        for side, k in (('long', None), ('short', D(200))):
            q = bars(m, k); ev = [json.loads(json.dumps(e, default=str)) for e in A.detect('EXAMPLE', q)]
            yield {'name': name, 'side': side, 'bars': [[x.t, *map(str, x[1:5])] for x in q], 'events': ev}

class Shared(unittest.TestCase):
    def test_examples_file(self):                           # общий файл для сверки с отображением на графике
        self.assertEqual(json.loads(pathlib.Path(__file__).with_name('examples.json').read_text('utf8')), list(cases()))

def walk(seed, n=1600):
    """Случайный ряд с крупным шагом цены: много равных уровней и касаний границы."""
    r = random.Random(seed); p, out, drift = 500, [], 0
    for i in range(n):
        if r.random() < .06: drift = r.choice((-3, -1, 0, 0, 1, 3))
        o = p + (r.choice((-4, 4)) if r.random() < .03 else 0); c = max(50, o + drift + r.randint(-4, 4)); h, l = max(o, c) + r.randint(0, 2), min(o, c) - r.randint(0, 2); p = c
        out.append(A.bar(DAY + i * A.M15, o, h, l, c))
    return out

class Random(unittest.TestCase):
    N = 150
    def test_against_oracle(self):
        seen = collections.Counter()
        for s in range(self.N):
            m = walk(s); a = sorted(flat(A.detect('T', m)), key=repr); b = sorted(oracle.find(m, 'long') + oracle.find(m, 'short'), key=repr); self.assertEqual(a, b, s); seen.update((x[0], x[5]) for x in a)
        self.assertGreater(seen['reaction', None], 5)
        for why in ('no_sweep', 'choch_timeout', 'no_fvg', 'fvg_touched_before_choch', 'retest_closed_inside', 'h1_close_beyond_sweep', 'h4_close_beyond_zone'): self.assertGreater(seen['reject', why], 0, why)
    def test_near_example(self):                            # эталон с 1–4 случайно изменёнными M15 после начала свипа: все исходы рядом с границей
        seen = collections.Counter(); r = random.Random(22122026)
        for n in range(1000):
            m = base(); fill(m, '14:30', '23:00', '102', '103', '101.3', '102')
            for t in r.sample(sorted(k for k in m if k >= at('09:00')), r.randint(1, 4)):
                o, c = (D(r.choice(('92', '94', '95', '96', '97', '99.5', '100', '101', '101.5', '102', '103', '103.5'))) for _ in 'oc')
                m[t] = (o, max(o, c) + r.choice((0, D('.5'), 1)), min(o, c) - r.choice((0, D('.5'), 1, 5)), c)
            q = bars(m, D(200) if n % 2 else None); a = sorted(flat(A.detect('T', q)), key=repr)
            self.assertEqual(a, sorted(oracle.find(q, 'long') + oracle.find(q, 'short'), key=repr), n); seen.update((x[0], x[5]) for x in a)
        self.assertGreater(seen['reaction', None], 200)
        for why in ('no_sweep', 'choch_timeout', 'no_fvg', 'fvg_touched_before_choch', 'retest_closed_inside', 'retest_jumped', 'h1_close_beyond_sweep'): self.assertGreater(seen['reject', why], 5, why)
    def test_no_lookahead(self):                            # другое будущее не меняет уже выданные события
        for s in range(40):
            m, r = walk(s), random.Random(s); k = r.randrange(300, 1500); other = walk(s + 9000)
            a = [e for e in A.detect('T', m) if e['T'] <= m[k].t]; self.assertEqual(a, A.detect('T', m[:k])); self.assertEqual(a, [e for e in A.detect('T', m[:k] + other[k:]) if e['T'] <= m[k].t])
    def test_mirror(self):
        for s in range(40):
            m = walk(s); f = lambda b: A.bar(b.t, 100_000 - b.o, 100_000 - b.l, 100_000 - b.h, 100_000 - b.c); sw = {'long': 'short', 'short': 'long'}
            self.assertEqual(sorted(flat(A.detect('T', m)), key=repr), sorted(((k, sw[d], *r) for k, d, *r in flat(A.detect('T', list(map(f, m))))), key=repr))

if __name__ == '__main__': unittest.main()
