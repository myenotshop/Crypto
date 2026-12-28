"""python3 -B test_recover07.py ЗАКРЕПЛЁННОЕ"""
import dataclasses
import itertools
import json
import sys
import unittest
from fractions import Fraction
from math import comb
from random import Random

import lab07r as L
from recover07 import ASKS, GRACE, SIZE, TAIL, TICKS, WINDOWS, Gate, Journal, need

P0 = 900
START = 500
TIMES = tuple((START + 10 * (i + 1), START + 10 * (i + 1) + 20) for i in range(TICKS))
SIGNAL = dict(why='weakened', at=START, claim='a' * 64, trigger=33)
SEEDS = range(109000, 109030)


def signal(**k):
    return dict(SIGNAL, **k)


def play(ys, delay=1, gate=None, stop=TICKS, silent=(), answers=None):
    """ys — исход позиции или None. answers: позиция -> (задержка, исход) на запрос."""
    g, box = gate or Gate(SIGNAL, P0, 1, TIMES), []
    events = sorted((TIMES[i][1] + (delay(i) if callable(delay) else delay), TIMES[i][0], y, False)
                    for i, y in enumerate(ys) if y is not None and i not in silent)
    for n in range(stop):
        for e in [e for e in sorted(events) if e[0] <= TIMES[n][0]]:
            g.observe(e[1], e[0], e[2], e[3])
            events.remove(e)
        card, asks = g.advance()
        for at in asks:
            box.append((card.at, at))
            got = (answers or {}).get((at - START) // 10 - 1)
            if got:
                events.append((card.at + got[0], at, got[1], True))
    return g, box


class Rule(unittest.TestCase):
    def test_need_by_definition(self):
        for p0 in (900, 800):
            q, k = Fraction(p0 - 150, 1000), need(p0)
            tail = lambda k: sum(comb(SIZE, j) * q ** j * (1 - q) ** (SIZE - j) for j in range(k, SIZE + 1))
            self.assertLessEqual(tail(k), Fraction(1, 40))
            self.assertGreater(tail(k - 1), Fraction(1, 40))
        self.assertEqual((need(900), need(800)), (44, 40))

    def test_boundary(self):
        for errors, state in ((6, 'opened'), (7, 'refused')):
            ys = ([0] * errors + [1] * (SIZE - errors)) + [0] * SIZE
            self.assertEqual(play(ys)[0].state, state)

    def test_windows_do_not_slide(self):
        """44 успеха из 50 подряд, но поперёк границы окон, возврата не дают."""
        ys = [0] * 25 + [1] * 50 + [0] * 25
        self.assertEqual(play(ys)[0].state, 'refused')

    def test_second_window_after_failed_first(self):
        g, _ = play([0] * SIZE + [1] * SIZE)
        self.assertEqual((g.state, g.cards[-1].window), ('opened', 1))

    def test_opens_at_the_needed_confirmation(self):
        g, _ = play([1] * SIZE * WINDOWS)
        first = next(c for c in g.cards if c.state == 'opened')
        self.assertEqual(first.good[0], 44)
        self.assertEqual(first.step, 43 + 3)                     # 44-й исход известен через 21 тик


class Evidence(unittest.TestCase):
    def test_silence_never_opens(self):
        g, box = play([None] * 100)
        self.assertEqual((g.state, g.cards[-1].good, g.cards[-1].known), ('refused', (0, 0), (0, 0)))
        self.assertEqual(len(box), ASKS * WINDOWS)
        g, _ = play([1] * 43 + [None] * 57)
        self.assertEqual(g.state, 'refused')

    def test_old_restored_outcomes_do_not_count(self):
        g = Gate(SIGNAL, P0, 1, TIMES)
        for at in range(0, START + 10, 10):
            self.assertFalse(g.observe(at, START + 5, 1))
        play([None] * 100, gate=g)
        self.assertEqual((g.state, g.cards[-1].good), ('refused', (0, 0)))

    def test_missing_only_lowers(self):
        """Чем меньше пришло, тем не раньше возврат. Перебор случайных потерь."""
        r = Random(3)
        for _ in range(150):
            ys = [int(r.random() < .93) for _ in range(100)]
            full = play(ys)[0]
            part = play([y if r.random() < .95 else None for y in ys])[0]
            for a, b in zip(part.cards, full.cards):
                self.assertFalse(a.state == 'opened' and b.state != 'opened')

    def test_repeat_is_not_new_evidence(self):
        g, _ = play([1] * 40 + [None] * 60, stop=60)
        before = g._count(10 ** 6)
        for _ in range(50):
            self.assertFalse(g.observe(TIMES[3][0], TIMES[60][0], 1))
        self.assertEqual(g._count(10 ** 6), before)
        with self.assertRaises(ValueError):
            g.observe(TIMES[3][0], TIMES[60][0], 0)

    def test_same_instant_is_not_visible(self):
        g, _ = play([1] * 100, delay=10)                         # приходит ровно в момент решения
        first = next(c for c in g.cards if c.state == 'opened')
        self.assertEqual(first.step, 43 + 4)

    def test_late_answer_and_deadline(self):
        late = lambda i: 1 if i < 43 else TIMES[TICKS - 1][0] - TIMES[43][1] - (1 if i == 43 else 0)
        ys = [1] * 44 + [None] * 56
        self.assertEqual(play(ys, delay=late)[0].state, 'opened')
        late = lambda i: 1 if i < 43 else TIMES[TICKS - 1][0] - TIMES[43][1]
        self.assertEqual(play(ys, delay=late)[0].state, 'refused')


class Requests(unittest.TestCase):
    def test_once_after_grace_within_limit(self):
        g, box = play([None if i % 9 == 0 else 1 for i in range(100)], answers={})
        self.assertEqual(len(set(at for _, at in box)), len(box))
        for when, at in box:
            self.assertGreaterEqual(when - (at + 20), GRACE)
            self.assertLess(when - (at + 20), GRACE + 10)
            self.assertEqual(((at - START) // 10 - 1) % 9, 0)
        for w in range(WINDOWS):
            self.assertLessEqual(sum(((at - START) // 10 - 1) // SIZE == w for _, at in box), ASKS)

    def test_answers_restore_support(self):
        ys = [None if i < 8 else 1 for i in range(50)] + [0] * 50
        self.assertEqual(play(ys)[0].state, 'refused')
        self.assertEqual(play(ys, answers={i: (5, 1) for i in range(8)})[0].state, 'opened')

    def test_hopeless_window_is_not_asked(self):
        _, box = play([0] * 7 + [None] * 43 + [0] * 50)
        self.assertEqual(box, [])

    def test_answer_needs_request(self):
        g, _ = play([None] * 100, stop=2)
        with self.assertRaises(ValueError):
            g.observe(TIMES[0][0], TIMES[0][1] + 5, 1, audit=True)


class Boundaries(unittest.TestCase):
    """Те же три дефекта, что найдены в AUDIT07 при приёмке №1145, плюс перезапуск."""

    def test_no_early_or_arbitrary_card(self):
        g = Gate(SIGNAL, P0, 1, TIMES)
        self.assertFalse(hasattr(g, 'card') or hasattr(g, 'requests'))
        self.assertEqual((g.cards, g.state), ((), 'waiting'))
        card, asks = g.advance()
        self.assertEqual((card.at, card.asked, asks), (TIMES[0][0], 0, ()))
        with self.assertRaises(ValueError):
            g.observe(TIMES[0][0], TIMES[0][1] - 1, 1)           # до срока
        with self.assertRaises(ValueError):
            g.observe(TIMES[0][0] + 1, TIMES[5][1], 1)           # неизвестная позиция
        g.observe(TIMES[0][0], TIMES[4][0], 1)
        with self.assertRaises(ValueError):
            g.advance()                                          # решение задним числом

    def test_passport_is_a_copy(self):
        s, times = signal(), [list(t) for t in TIMES]
        g = Gate(s, P0, 1, times)
        body, sha = g.passport, g.sha
        s.update(why='confident', at=0)
        times[0][0] = 1
        play([1] * 100, gate=g)
        self.assertEqual((g.passport, g.sha), (body, sha))
        self.assertEqual({c.gate for c in g.cards}, {sha})
        with self.assertRaises(AttributeError):
            g.sha = 'x'

    def test_card_is_immutable(self):
        g, _ = play([1] * 100, stop=70)
        old = g.cards[10]
        text = repr(old)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            old.state = 'opened'
        with self.assertRaises(TypeError):
            old.good[0] = 50
        play_on = [g.advance() for _ in range(3)]
        self.assertEqual(repr(g.cards[10]), text)
        self.assertEqual(len(play_on), 3)

    def test_bad_passports(self):
        shifted = [(a - 10, b - 10) for a, b in TIMES]
        for args in ((signal(why='suspect'), P0, 1, TIMES), (SIGNAL, P0, 1, shifted), (SIGNAL, P0, 1, TIMES[:-1]),
                     (SIGNAL, 100, 1, TIMES), (SIGNAL, .9, 1, TIMES), (SIGNAL, P0, True, TIMES)):
            with self.assertRaises(ValueError):
                Gate(*args)

    def test_restart_keeps_everything(self):
        j = Journal()
        g = j.open(SIGNAL, P0, 1, TIMES)
        play([0] * 30, gate=g, stop=40)
        again = j.open(signal(), P0, 1, TIMES)
        self.assertIs(again, g)
        self.assertEqual(again.cards[-1].known[0], 30)
        moved = [(a + 400, b + 400) for a, b in TIMES]
        with self.assertRaises(ValueError):
            j.open(signal(at=START + 400), P0, 1, moved)         # тот же ряд, более поздняя карточка
        with self.assertRaises(ValueError):
            j.open(signal(at=START + 400, claim='b' * 64), P0, 1, moved)      # прошлый не разрешён
        self.assertEqual(len(j.signals), 1)

    def test_new_episode_is_separate(self):
        j = Journal()
        g = j.open(SIGNAL, P0, 1, TIMES)
        play([1] * 100, gate=g)
        opened = next(c.at for c in g.cards if c.state == 'opened')
        shift = lambda at: [(at + 10 * (i + 1), at + 10 * (i + 1) + 20) for i in range(TICKS)]
        with self.assertRaises(ValueError):
            j.open(signal(at=opened, claim='b' * 64), P0, 1, shift(opened))
        h = j.open(signal(at=opened + 300, claim='b' * 64), P0, 1, shift(opened + 300))
        self.assertNotEqual(h.sha, g.sha)
        self.assertEqual((h.state, h.cards, h._known), ('waiting', (), {}))
        self.assertEqual([s['claim'][0] for s in j.signals], ['a', 'b'])
        self.assertEqual(g.state, 'opened')

    def test_decision_is_sticky_and_final(self):
        g, _ = play([1] * 44 + [0] * 56)
        states = [c.state for c in g.cards]
        self.assertEqual(states, sorted(states, key=('waiting', 'opened').index))
        with self.assertRaises(ValueError):
            g.advance()


class Stand(unittest.TestCase):
    def worlds(self):
        for scene, mode, seed in itertools.product(('strong', 'recover', 'false50'), L.MODES, SEEDS[:12]):
            w = L.World(scene, P0, seed)
            cards, _ = L.audit_run(w, 0, 'first', L.N - 1, True)
            if w.s is not None:
                yield L.World(scene, P0, seed, mode, w.s), cards

    def test_future_swap(self):
        """Все исходы и ответы с позиции s+k и позже подменены: карточки до этого решения те же."""
        seen = 0
        for w, cards in self.worlds():
            a = L.gate_run(w, cards[w.s][1]).cards
            for k in (5, 30, 60):
                x = L.World(w.scene, P0, w.seed, w.mode, w.s)
                r = Random(k)
                for i in range(w.s + k, len(L.T)):
                    x.u[i], x.f[i], x.a[i] = r.random(), (r.random(),) * 2, (r.random(),) * 2
                b = L.gate_run(x, cards[w.s][1]).cards
                self.assertEqual(a[:k], b[:k])                   # решение s+k не видит собственного исхода
                seen += a != b
        self.assertGreater(seen, 20)

    def test_original_never_returns(self):
        for w, cards in self.worlds():
            self.assertTrue(all(c['why'] == 'weakened' and c['answer'] is None for i, c in cards if i >= w.s))

    def test_signal_same_for_every_channel_and_repeatable(self):
        for seed in SEEDS[:8]:
            job = ('strong', P0, seed, L.MODES)
            a, b = L.one(job), L.one(job)
            self.assertEqual(json.dumps(a), json.dumps(b))

    def test_counts_by_hand(self):
        """Возврат и число запросов пересчитаны прямо из мира, без движка."""
        for w, cards in self.worlds():
            if w.mode != 'full':
                continue
            g = L.gate_run(w, cards[w.s][1])
            hits = [w.y(w.s + 1 + i) for i in range(100)]
            want = any(sum(hits[k * SIZE:(k + 1) * SIZE]) >= 44 for k in range(WINDOWS))
            self.assertEqual(g.state == 'opened', want)
            self.assertEqual(g.cards[-1].asked, 0)

    def test_price(self):
        w = L.World('strong', P0, 109000, 'full', 40)
        x = L.price(w, [41, 42, 43], 5)
        hits = sum(w.y(i) for i in (41, 42, 43))
        self.assertAlmostEqual(x['utility'], (hits - 3 * (3 - hits) - .5) / 150)
        self.assertEqual((x['good_n'], x['good_held']), (0, 0))


if __name__ == '__main__':
    sys.argv[1:] = []
    unittest.main()
