"""python3 -B test_audit07.py ЗАКРЕПЛЁННОЕ"""
import itertools
import sys
import unittest
from random import Random

import lab07a as L
from slow07 import N, passport, path

import audit07
from audit07 import GRACE, LIMIT, Audit, draw, weighted

T, L8 = L.TIMES, L.LIMITS['800']
CLAIM = passport('t', 1, 800, T)
SEEDS = range(89000, 89030)               # не калибровка и не проверка
KEYS = ('why', 'trigger', 'answer', 'p', 'low', 'high', 'known', 'gaps', 'due')
SHORT = lambda cards: [tuple(c[k] for k in KEYS) for c in cards]


def cell(scene='weak', p0=800, delivery='errors', kind='clean', seed=89000, b=10, method='audit', **k):
    feed, truth, answers, secret = L.world(scene, p0, delivery, kind, seed)
    claim = passport('t', 1, p0, T)
    return L.play(claim, feed, answers, b, secret, L.LIMITS[str(p0)], method, **k)


def spy(run):
    """Возвращает движок, который создал play."""
    box, real = [], L.Audit
    def make(*a, **k):
        box.append(real(*a, **k))
        return box[-1]
    L.Audit = make
    try:
        return run(), box[0]
    finally:
        L.Audit = real


class Score(unittest.TestCase):
    def test_same_as_slow07(self):
        r = Random(1)
        for p0 in (800, 900):
            ys = tuple(int(r.random() < .7) for _ in range(N))
            for a, b in zip(weighted(p0, tuple(1 - y for y in ys)), path(p0, ys)):
                self.assertAlmostEqual(a / b, 1, places=9)

    def test_fair_when_every_error_is_hidden(self):
        """Среднее W равно 1 при точной доле p0, если жребий честный, какой бы ни была потеря."""
        for p0, pi in ((800, .25), (900, .5)):
            for rule in (lambda past, y: not y, lambda past, y: sum(past) % 2 == 0, lambda past, y: True):
                mean = 0
                for ys in itertools.product((0, 1), repeat=5):
                    for us in itertools.product((0, 1), repeat=5):
                        w, zs = 1, []
                        for i, (y, u) in enumerate(zip(ys, us)):
                            w *= (p0 / 1000 if y else 1 - p0 / 1000) * (pi if u else 1 - pi)
                            zs.append((1 - y) * (u / pi if rule(ys[:i], y) else 1))
                        mean += w * weighted(p0, tuple(zs))[-1]
                self.assertAlmostEqual(mean, 1, places=9)

    def test_error_only_raises(self):
        r = Random(2)
        for _ in range(200):
            zs = [r.choice((0, 0, 0, 1, 4)) for _ in range(40)]
            i = r.randrange(40)
            a, b = (weighted(800, tuple(zs[:i] + [z] + zs[i + 1:])) for z in (0, 1))
            self.assertTrue(all(x <= y for x, y in zip(a, b)))

    def test_card_by_definition(self):
        """Счёт карточки пересчитан из движка по тексту плана."""
        for s in SEEDS:
            for d in ('late', 'errors'):
                (cards, _), a = spy(lambda: cell(delivery=d, seed=s, b=5))
                at, zs, fs = cards[-1]['at'], [], []
                for i, (_, due) in enumerate(T):
                    if due >= at:
                        break
                    r = a.known.get(i)
                    miss = int(r is not None and r[0] < at and r[1] == 0)
                    fs.append(miss)
                    zs.append(miss * (1 if i not in a.fate else a.fate[i]))
                both = [(x + y) / 2 for x, y in zip(weighted(800, tuple(fs)), weighted(800, tuple(zs)))]
                self.assertAlmostEqual(cards[-1]['score'], both[-1], delta=1e-5 * max(1, both[-1]))
                self.assertEqual(cards[-1]['why'] == 'weakened', max(both) >= LIMIT)


class Lottery(unittest.TestCase):
    def test_uniform_and_reproducible(self):
        us = [draw(f'x{s}', i) for s in range(500) for i in range(N)]
        for q in (.25, .5):
            self.assertAlmostEqual(sum(u < q for u in us) / len(us), q, delta=.01)
        self.assertEqual(us[:N], [draw('x0', i) for i in range(N)])

    def test_budget_grace_order(self):
        for s in SEEDS:
            for b in (0, 5, 10, 20):
                (_, info), a = spy(lambda: cell(delivery='late', seed=s, b=b))
                self.assertLessEqual(len(a.asked), b)
                self.assertEqual(info['asked'], len(a.asked))
                self.assertEqual(list(a.fate), sorted(a.fate))
                for i, t in a.asked.items():
                    self.assertTrue(GRACE <= t - T[i][1] < GRACE + 10)
                    self.assertLess(draw(a.secret, i), b / 20)
                    self.assertEqual(a.fate[i], 20 / b)
                full = max(a.asked, default=N) if len(a.asked) == b else N
                for i, w in a.fate.items():
                    if i not in a.asked:
                        self.assertEqual(w, 1 if i > full or not b else 0)

    def test_blind_to_outcomes(self):
        """Те же времена прихода, все исходы перевёрнуты: запросы те же."""
        for s in SEEDS:
            feed, _, answers, secret = L.world('weak', 800, 'errors', 'biased', s)
            flip = [(t, i, 1 - y) for t, i, y in feed], [x and (x[0], 1 - x[1]) for x in answers]
            asked = [spy(lambda: L.play(CLAIM, f, w, 10, secret, L8, 'audit'))[1].asked
                     for f, w in ((feed, answers), flip)]
            self.assertEqual(*asked)

    def test_same_draw_for_every_budget(self):
        for s in SEEDS:
            a, b = (spy(lambda: cell(seed=s, b=k))[1] for k in (5, 20))
            cap = max(b.asked, default=N) if len(b.asked) == 20 else N
            self.assertTrue(all(i in b.asked for i in a.asked if i <= cap))


class Channel(unittest.TestCase):
    def test_no_budget_or_no_answer_is_slow07(self):
        for scene, p0, d, _ in L.CELLS[::3]:
            for s in SEEDS[:4]:
                feed, _ = L.lab.make(scene, p0, d, s)
                claim, lim = passport('t', 1, p0, T), L.LIMITS[str(p0)]
                zero = SHORT(L.lab.play(claim, feed, lim))
                for b, answers in ((0, [(1, 0)] * N), (10, [None] * N)):
                    cards, info = L.play(claim, feed, answers, b, 'x', lim, 'fill')
                    self.assertEqual(SHORT(cards), zero)
                    self.assertEqual((info['back'], info['errors']), (0, 0))

    def test_silence_is_not_a_result(self):
        """Молчание канала не подтверждает исход и не добавляет уверенности."""
        cards, info = cell('stable', kind='dead', b=20)
        live, more = cell('stable', kind='clean', b=20)
        self.assertGreater(info['asked'], 0)
        self.assertEqual(info['back'], 0)
        self.assertGreater(more['back'], 0)
        self.assertLess(cards[-1]['known'], live[-1]['known'])
        self.assertGreater(info['holes'], more['holes'])

    def test_late_outcome_is_not_an_answer(self):
        """Исход дошёл сам, канал сверки молчал: попытка не подтверждена."""
        infos = [cell(delivery='late', kind='dead', seed=s, b=20)[1] for s in SEEDS]
        self.assertEqual({x['back'] for x in infos}, {0})
        self.assertGreater(sum(x['own'] for x in infos), 50)

    def test_silence_never_accuses_more(self):
        n = 0
        for s in SEEDS:
            for k in ('biased', 'dead', 'slow'):
                a, b = (cell(kind=x, seed=s)[0][-1]['score'] for x in (k, 'clean'))
                self.assertLessEqual(a, b + 1e-6)
                n += a < b
        self.assertGreater(n, 10)

    def test_never_bolder_than_known(self):
        for scene, p0, d, k in L.CELLS:
            self.assertEqual(L.one((scene, p0, d, k, SEEDS[7]))['bolder'], 0)

    def test_alarm_is_never_withdrawn(self):
        n = 0
        for s in SEEDS:
            for m in ('fill', 'audit'):
                for d in ('late', 'errors'):
                    cards = cell(delivery=d, seed=s, p0=900, method=m, b=5)[0]
                    flags = [c['why'] == 'weakened' for c in cards]
                    self.assertEqual(flags, sorted(flags))
                    self.assertEqual(cell(delivery=d, seed=s, p0=900, method=m, b=5, last=True)[0], cards[-1:])
                    n += flags[-1]
        self.assertGreater(n, 20)

    def test_kinds(self):
        ys = [int(Random(i).random() < .5) for i in range(4000)]
        x = {k: L.channel(k, ys, 'k') for k in (*L.CHANNELS, 'liar')}
        gone = lambda k, y: sum(a is None for a, b in zip(x[k], ys) if b == y) / ys.count(y)
        self.assertEqual((gone('clean', 0), gone('slow', 0), gone('dead', 1)), (0, 0, 1))
        self.assertAlmostEqual(gone('biased', 0), .80, delta=.03)
        self.assertAlmostEqual(gone('biased', 1), .05, delta=.02)
        self.assertEqual({a[0] for a in x['clean']}, set(range(1, 21)))
        self.assertGreater(max(a[0] for a in x['slow']), 290)
        for k in ('clean', 'slow'):
            self.assertEqual([a[1] for a in x[k]], ys)
        wrong = [a[1] != b for a, b in zip(x['liar'], ys)]
        self.assertAlmostEqual(sum(wrong) / ys.count(1), .30, delta=.03)
        self.assertFalse(any(w for w, y in zip(wrong, ys) if not y))


class Future(unittest.TestCase):
    def test_nothing_later_matters(self):
        """Всё, что пришло в момент решения или позже, подменено; карточки и запросы до него те же."""
        for n, (scene, p0, d, k) in enumerate(L.CELLS):
            feed, _, answers, secret = L.world(scene, p0, d, k, SEEDS[n % 30])
            claim = passport('f', 1, p0, T)
            run = lambda f, w: L.play(claim, f, w, 10, secret, L.LIMITS[str(p0)], 'audit')[0]
            base, a = spy(lambda: run(feed, answers))
            for cut in (0, 6, 20, 41, 79):
                at = T[cut][0]
                past = {i for i, r in a.known.items() if r[0] < at}
                old = [x for x in feed if x[0] < at]
                for y in (0, 1):
                    later = [(max(at, T[i][1]), i, y) for i in range(N) if i not in past]
                    fake = [answers[i] if i in past else (1000, y) for i in range(N)]
                    other = run(sorted(old + later), fake)
                    self.assertEqual(base[:cut + 1], other[:cut + 1])

    def test_answer_is_seen_only_later(self):
        a = Audit(CLAIM, 20, 'x', L8)
        while not a.asked:
            at, asked = a.advance()
        with self.assertRaises(ValueError):
            a.observe(asked[0], at, 0, True)
        a.observe(asked[0], at + 10, 0, True)
        nxt, _ = a.advance()
        self.assertEqual((nxt, a.card(nxt)['known']), (at + 10, 0))
        nxt, _ = a.advance()
        self.assertEqual(a.card(nxt)['known'], 1)

    def test_known_in_time_is_not_a_candidate(self):
        a = Audit(CLAIM, 20, 'x', L8)
        for i in range(8):
            if i == 5:
                a.observe(0, 49, 1)
            a.advance()
        self.assertNotIn(0, a.fate)
        self.assertIn(1, a.asked)


class Frozen(unittest.TestCase):
    def test_input_errors(self):
        a = Audit(CLAIM, 5, 'x', L8)
        for args in ((80, 900, 1), (0, 19, 1), (0, 21, 2), (0, 21, True), (0, 60, 1, True)):
            with self.assertRaises(ValueError):
                a.observe(*args)
        a.observe(0, 21, 1)
        a.observe(0, 30, 1)                       # повтор не сдвигает время первого прихода
        self.assertEqual(a.known[0], (21, 1))
        with self.assertRaises(ValueError):
            a.observe(0, 31, 0)
        with self.assertRaises(ValueError):
            a.observe(1, 29, 1)
        for b, m in ((21, 'audit'), (-1, 'audit'), (5., 'audit'), (5, 'other')):
            with self.assertRaises(ValueError):
                Audit(CLAIM, b, 'x', L8, m)

    def test_one_series(self):
        a = Audit(CLAIM, 5, 'x', L8)
        for _ in range(N):
            a.advance()
        with self.assertRaises(ValueError):
            a.advance()

    def test_passport_covers_the_lottery(self):
        shas = {Audit(CLAIM, b, s, L8, m).sha for b in (5, 10) for s in 'xy' for m in ('fill', 'audit')}
        self.assertEqual(len(shas), 8)
        cards = cell(b=5)[0]
        self.assertEqual(len({c['claim'] for c in cards}), 1)

    def test_replay(self):
        self.assertEqual(cell(b=5), cell(b=5))


class Stand(unittest.TestCase):
    def test_price(self):
        cards = [dict(why='confident', trigger=None, answer=1, p=800)] * N
        truth = dict(ys=[1] * N, ps=[.8] * N)
        r = L.measure(cards, truth, 800, None, N, .5, dict(asked=8))
        self.assertAlmostEqual(r['net'], 1 - .01)
        self.assertAlmostEqual(r['more'], .5)

    def test_pairing(self):
        row = lambda fa, a, fb, b: dict(X=dict(false=fa, found=a), Y=dict(false=fb, found=b))
        rs = [row(False, None, False, 3), row(False, 2, False, 3), row(True, None, False, None), row(False, 1, False, None)]
        self.assertEqual(L.paired(rs, 'X', 'Y')[:2], [3, 0])

    def test_twins(self):
        ts = [L.twin(s) for s in SEEDS]
        for k in ts[0]:
            same = sum(t[k][0] for t in ts)
            (self.assertEqual if k == 'ZERO' or k.startswith('mute') else self.assertLess)(same, len(ts))

    def test_counts(self):
        for s in SEEDS[:5]:
            r = L.one(('weak', 900, 'errors', 'clean', s))
            i = r['AUDIT20']['info']
            self.assertLessEqual(i['errors'], i['back'])
            self.assertLessEqual(i['back'], i['asked'])
            self.assertLessEqual(i['holes'], r['AUDIT5']['info']['holes'])
            self.assertTrue(all(w > GRACE for w in i['waits']))


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1])
