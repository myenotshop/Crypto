"""python3 -B test_slow07.py ЗАКРЕПЛЁННОЕ"""
import itertools
import json
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from random import Random

import lab07s as lab
import slow07
from slow07 import HIT, MISS, N, Watch, judge, passport, scores

T, L8, L9 = lab.TIMES, lab.LIMITS['800'], lab.LIMITS['900']
TEST_SEEDS = range(69000, 69030)          # не калибровка и не проверка
CLAIM = passport('t', 1, 800, T)
ALL = [(s, p, d) for s, p, d in lab.CELLS]


def full(ys):
    return [(T[i][1] + 1, i, y) for i, y in enumerate(ys)]


class Score(unittest.TestCase):
    def test_by_definition(self):
        """Рекурсия равна прямой сумме по всем началам ослабления."""
        rnd = Random(1)
        for p0 in (800, 900):
            ys = [int(rnd.random() < .7) for _ in range(N)]
            got = list(scores(p0, ys))
            for n in (1, 2, 17, 80):
                want = Fraction(N - n, N)
                for q in (p0 - 150, p0 - 300):
                    for k in range(n):
                        x = Fraction(1, 2 * N)
                        for y in ys[k:n]:
                            x *= Fraction(q, p0) if y else Fraction(1000 - q, 1000 - p0)
                        want += x
                self.assertAlmostEqual(got[n - 1], float(want), places=7 if want < 1e5 else 0)

    def test_fair_game(self):
        """При доле ровно p0 среднее счёта равно 1 на любой позиции."""
        for p0 in (800, 900):
            for n in (1, 5, 10):
                m = 0
                for ys in itertools.product((0, 1), repeat=n):
                    m += (p0 / 1000) ** sum(ys) * (1 - p0 / 1000) ** (n - sum(ys)) * list(scores(p0, ys))[-1]
                self.assertAlmostEqual(m, 1, places=9)

    def test_error_only_raises(self):
        rnd = Random(2)
        for _ in range(200):
            ys = [int(rnd.random() < .8) for _ in range(40)]
            i = rnd.randrange(40)
            a, b = (list(scores(800, ys[:i] + [y] + ys[i + 1:])) for y in (HIT, MISS))
            self.assertTrue(all(x <= y for x, y in zip(a, b)))
            self.assertLess(a[-1], b[-1])

    def test_limits_recomputed(self):
        """Калибровка воспроизводится на другом потоке чисел."""
        for p0, lim in ((800, L8), (900, L9)):
            rnd, k, w, n = Random(f'other/{p0}'), 0, 0, 10000
            for _ in range(n):
                path = list(scores(p0, [int(rnd.random() * 1000 < p0) for _ in range(N)]))
                k += max(path) >= lim['H']
                w += sum(x >= lim['Hw'] for x in path)
            self.assertAlmostEqual(k / n, .04, delta=.008)
            self.assertAlmostEqual(w / n / N, .10, delta=.01)


class Missing(unittest.TestCase):
    def test_bounds_hold_for_every_completion(self):
        rnd = Random(3)
        for _ in range(60):
            seen = [rnd.choice((0, 1, 1, 1, None)) for _ in range(14)]
            gaps = [i for i, y in enumerate(seen) if y is None][:7]
            seen = [1 if y is None and i not in gaps else y for i, y in enumerate(seen)]
            c = judge(800, seen, 1e9, 1e9)
            for fill in itertools.product((0, 1), repeat=len(gaps)):
                x = list(seen)
                for i, y in zip(gaps, fill):
                    x[i] = y
                m = list(scores(800, x))[-1]
                self.assertTrue(c['low'] - 1e-6 <= m <= c['high'] + 1e-6)

    def test_never_bolder_and_never_accuses_more(self):
        """Т1 и Т2 на случайных лентах с произвольной потерей."""
        rnd = Random(4)
        spoke = accused = 0
        for _ in range(4000):
            p0, lim = rnd.choice(((800, L8), (900, L9)))
            p, a, b = rnd.uniform(.4, .95), rnd.choice((0, .1, .5)), rnd.choice((0, .1, .5, 1))
            ys = [int(rnd.random() < p) for _ in range(rnd.randrange(1, 78))]
            seen = [None if rnd.random() < (a if y else b) else y for y in ys]
            part, whole = (judge(p0, x, lim['H'], lim['Hw']) for x in (seen, ys))
            if part['why'] == 'confident':
                spoke += 1
                self.assertEqual(whole['why'], 'confident')
            if part['why'] == 'weakened':
                accused += 1
                self.assertEqual(whole['why'], 'weakened')
                self.assertLessEqual(whole['trigger'], part['trigger'])
        self.assertGreater(min(spoke, accused), 200)

    def test_all_errors_hidden_is_not_detection(self):
        ys = [1, 1, 0] * 26 + [1, 1]
        cards = lab.play(CLAIM, [x for x in full(ys) if x[2]], L8)
        self.assertNotIn('weakened', {c['why'] for c in cards})
        self.assertIsNone(cards[-1]['answer'])

    def test_refusal_counts_as_missed(self):
        cards = [dict(why='scarce', trigger=None, answer=None, p=None)] * N
        r = lab.score(cards, dict(ys=[0] * N, ps=[.5] * N), 800, 30)
        self.assertIsNone(r['found'])
        self.assertTrue(r['silent_end'])
        t = lab.total([r, r], [r, r], 30)
        self.assertEqual(t['missed'][:2], [2, 2])
        self.assertEqual(t['missed_but_silent'], [2, 2])

    def test_reasons(self):
        J = lambda seen, **k: judge(800, seen, L8['H'], L8['Hw'], **k)['why']
        self.assertEqual(J([1] * 3), 'scarce')
        self.assertEqual(J([1] * 4), 'confident')
        self.assertEqual(J([1] * 20 + [None] * 3), 'undetermined')   # три ошибки подряд были бы подозрением
        self.assertEqual(J([1] * 20 + [None] * 3, pessimism=False), 'confident')
        self.assertEqual(J([1] * 20 + [None] * 4), 'scarce')
        self.assertEqual(J([None] * 4 + [1] * 12), 'confident')
        self.assertEqual(J([1, 1, 0, 0, 1, 0]), 'suspect')
        self.assertEqual(J([1, 1, 0, None, 1, 0]), 'undetermined')
        self.assertEqual(J([1, 1, 0, None, 1, 0], pessimism=False), 'confident')
        self.assertEqual(J([0] * 12 + [1] * 60), 'weakened')
        self.assertEqual(J([None] * 3 + [0] * 5 + [1] * 70), 'undetermined')   # полный счёт мог достичь H


class Future(unittest.TestCase):
    def test_nothing_later_matters(self):
        """Всё, что пришло в момент решения или позже, меняется произвольно — карточки те же."""
        for n, (scene, p0, d) in enumerate(ALL):
            feed, _ = lab.make(scene, p0, d, TEST_SEEDS[n % 30])
            claim = passport('f', 1, p0, T)
            base = lab.play(claim, feed, lab.LIMITS[str(p0)])
            for cut in (0, 3, 20, 41, 79):
                at = T[cut][0]
                past = [x for x in feed if x[0] < at]
                got = {x[1] for x in past}
                for y in (0, 1):
                    later = [(max(at, T[i][1]), i, y) for i in range(N) if i not in got]
                    other = lab.play(claim, sorted(past + later), lab.LIMITS[str(p0)])
                    self.assertEqual(base[:cut + 1], other[:cut + 1])

    def test_same_instant_is_unseen(self):
        w = Watch(CLAIM, **{k: L8[k] for k in ('H', 'Hw')})
        for i in range(4):
            if i == 3:
                w.observe(0, T[3][0], 1)
            card = w.decide()
        self.assertEqual((card['due'], card['known']), (1, 0))

    def test_truth_is_not_in_the_feed(self):
        feed, truth = lab.make('weak', 800, 'errors', 69000)
        self.assertLess(len(feed), N)
        self.assertTrue(all(len(x) == 3 and x[2] == truth['ys'][x[1]] and x[0] > T[x[1]][1] for x in feed))

    def test_order_of_arrival(self):
        """Один набор известного — одна карточка, в каком бы порядке он ни пришёл."""
        ys = [int(Random(5).random() < .7) for _ in range(40)]
        cards = []
        for order in (range(40), reversed(range(40))):
            w = Watch(CLAIM, L8['H'], L8['Hw'])
            for _ in range(60):
                w.decide()
            for i in order:
                w.observe(i, T[60][0] - 1, ys[i])
            cards.append(w.decide())
        self.assertEqual(*cards)


class Frozen(unittest.TestCase):
    def test_passport(self):
        for bad in ((1, 800, T[:-1]), (1, .8, T), (2, 800, T), (1, 800, T[::-1]), (1, 1000, T),
                    (1, 800, ((0, 0),) + T[1:])):
            with self.assertRaises(ValueError):
                passport('x', *bad)
        self.assertNotEqual(CLAIM['sha'], passport('t', 1, 900, T)['sha'])
        cards = lab.play(CLAIM, full([0] * N), L8)
        self.assertEqual({c['claim'] for c in cards}, {CLAIM['sha']})
        self.assertEqual({c['p'] for c in cards} - {None}, set())

    def test_direction(self):
        ys = [int(Random(6).random() < .8) for _ in range(N)]
        down = passport('t', 0, 800, T)
        a, b = lab.play(CLAIM, full(ys), L8), lab.play(down, full([1 - y for y in ys]), L8)
        self.assertEqual([c['why'] for c in a], [c['why'] for c in b])
        self.assertEqual({c['answer'] for c in b} - {None}, {0})

    def test_no_restart(self):
        cards = lab.play(CLAIM, full([0] * 15 + [1] * 65), L8)
        first = next(i for i, c in enumerate(cards) if c['why'] == 'weakened')
        self.assertTrue(all(c['why'] == 'weakened' and c['trigger'] == cards[first]['trigger']
                            for c in cards[first:]))

    def test_series_ends(self):
        w = Watch(CLAIM, 10, 1)
        for _ in range(N):
            w.decide()
        with self.assertRaises(ValueError):
            w.decide()

    def test_no_backdating(self):
        w = Watch(CLAIM, 10, 1)
        for _ in range(9):
            w.decide()
        with self.assertRaises(ValueError):
            w.observe(0, T[8][0] - 1, 1)
        w.observe(0, 500, 1)
        with self.assertRaises(ValueError):
            w.decide()

    def test_bad_outcomes(self):
        w = Watch(CLAIM, 10, 1)
        for args in ((80, 900, 1), (-1, 900, 1), (0, 19, 1), (0, 21, 2), (0, 21, True)):
            with self.assertRaises(ValueError):
                w.observe(*args)
        w.observe(0, 21, 1)
        w.observe(0, 21, 1)
        with self.assertRaises(ValueError):
            w.observe(0, 21, 0)
        with self.assertRaises(ValueError):
            w.observe(1, 20, 1)


class Stand(unittest.TestCase):
    def test_worlds(self):
        P = lambda s, p: [round(lab.chance(s, p, i), 4) for i in (0, 19, 20, 29, 30, 49, 50, 60, 79)]
        self.assertEqual(P('weak', 900), [.9] * 4 + [.65] * 5)
        self.assertEqual(P('recover', 800), [.8, .8] + [.65] * 4 + [.8] * 3)
        self.assertEqual(P('fade', 900), [.9, .9, .9, .81, .8, .61, .6, .5, .5])
        self.assertEqual(P('over', 900), [.8] * 9)

    def test_loss_rates(self):
        for d, (h, e) in lab.LOSS.items():
            n, lost = [0, 0], [0, 0]
            for s in range(68000, 68400):
                feed, truth = lab.make('over', 800, d, s)
                got = {x[1] for x in feed}
                for i, y in enumerate(truth['ys']):
                    n[y] += 1
                    lost[y] += i not in got
            self.assertAlmostEqual(lost[1] / n[1], h, delta=.02)
            self.assertAlmostEqual(lost[0] / n[0], e, delta=.02)

    def test_scoring(self):
        """Счёт показателей на ряде, посчитанном вручную."""
        cards = [dict(why='confident', trigger=None, answer=1, p=800)] * 40 + \
                [dict(why='weakened', trigger=36, answer=None, p=None)] * 40
        truth = dict(ys=[1] * 30 + [0] * 50, ps=[.8] * 30 + [.65] * 50)
        r = lab.score(cards, truth, 800, 30)
        self.assertEqual((r['found'], r['false'], r['said'], r['right']), (10, False, 40, 30))
        self.assertAlmostEqual(r['utility'], (30 - 3 * 10) / 80)
        self.assertAlmostEqual(r['excess'], 8)
        self.assertEqual((r['good_held'], r['good_n']), (0, 30))
        self.assertAlmostEqual(r['bad_saved'], 40 * .4)
        early = [dict(c, trigger=29) if c['trigger'] else c for c in cards]
        r = lab.score(early, truth, 800, 30)
        self.assertEqual((r['found'], r['false']), (None, True))

    def test_ceiling(self):
        self.assertAlmostEqual(lab.ceiling(.8, .8, 47), .05, places=4)
        self.assertAlmostEqual(lab.ceiling(.5, .25, 1), .075, places=4)

    def test_twins(self):
        t = lab.twins(TEST_SEEDS)
        self.assertEqual(t['identical_cards'], [30, 30])
        self.assertAlmostEqual(t['truth'][0], .8, delta=.03)
        self.assertAlmostEqual(t['truth'][1], .65, delta=.03)

    def test_every_cell(self):
        for scene, p0, d in ALL:
            r = lab.one((scene, p0, d, 69001))
            self.assertEqual(r['bolder'], 0)
            self.assertEqual(sum(v for k, v in r['MAIN'].items() if k.startswith('why/')), N)
            self.assertEqual(r['ALWAYS']['said'], N)


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1])
