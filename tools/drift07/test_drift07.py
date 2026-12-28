"""python3 -B test_drift07.py [путь к path6h.py ядра SCR-005]. Без сети."""
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import lab07
from drift07 import Context, DAY, DEFAULTS, Monitor, encode, explain
from lab07 import HORIZON, events, series, simulate

HERE = Path(__file__).resolve().parent
core_path = None


def drive(m, rows, evs=None):
    out = []
    for t, kind, k, y in evs or events(rows):
        if kind:
            out.append(m.decide(rows[k][0], rows[k][1], rows[k][3], rows[k][4]))
        else:
            m.observe(rows[k][0], t, y)
    return out


def feed(m, ys, start=0, ctx='A', step=DAY):
    """Эпизоды подряд, исход вовремя; None — исход потерян."""
    cards = []
    for i, y in enumerate(ys):
        at = start + i * step
        cards.append(m.decide(f'{ctx}{at}', ctx, at, at + HORIZON))
        if y is not None:
            m.observe(f'{ctx}{at}', at + HORIZON, y)
    return cards


class Checks(unittest.TestCase):
    def monitor(self, *a, **k):
        m = Monitor(*a, **k)
        self.addCleanup(m.close)
        return m

    def test_future_never_changes_card(self):
        for delivery in ('time', 'late'):
            rows = series('flip', 1, delivery)
            base = drive(self.monitor(), rows)
            for cut in (0, 77, 130, 200):
                at = rows[cut][3]
                fake = [r if r[5] is None or r[5] < at else (*r[:6], 1 - r[6], r[7]) for r in rows]
                self.assertEqual(drive(self.monitor(), fake)[:cut + 1], base[:cut + 1])

    def test_simultaneous_outcome_not_used(self):
        a, b = self.monitor(), self.monitor()
        for m, last in ((a, 1), (b, 0)):
            feed(m, [1] * 6)
            m.decide('x', 'A', 6 * DAY, 7 * DAY)
            m.observe('x', 7 * DAY, last)
        first = [m.decide('y', 'A', 7 * DAY, 8 * DAY) for m in (a, b)]
        self.assertEqual(*first)
        later = [m.decide('z', 'A', 7 * DAY + 1, 8 * DAY) for m in (a, b)]
        self.assertEqual([c['yes'] for c in later], [7, 6])

    def test_simultaneous_outcome_kept_for_later(self):
        m = self.monitor()
        for i in (0, 1):
            m.decide(str(i), 'A', i, 5 + i)
        m.observe('0', 5, 1)
        m.observe('1', 6, 1)
        self.assertEqual(m.decide('2', 'A', 6, 9)['n'], 1)
        self.assertEqual(m.decide('3', 'A', 7, 9)['n'], 2)

    def test_contexts_isolated(self):
        a, b = series('stable90', 3), series('flip', 3)
        mixed = [y if y[1] == 'A' else x for x, y in zip(a, b)]
        one, two = (drive(self.monitor(), r) for r in (a, mixed))
        self.assertEqual([c for c in one if c['context'] == 'B'],
                         [c for c in two if c['context'] == 'B'])
        self.assertNotEqual(one, two)

    def test_arrival_order_irrelevant(self):
        for seed in range(12):
            rng = Random(seed)
            ys = [int(rng.random() < (.9 if i < 20 else .1)) for i in range(40)]
            cards = []
            for order in (range(40), reversed(range(40)), rng.sample(range(40), 40)):
                m = self.monitor()
                for i in range(40):
                    m.decide(str(i), 'A', i, 100)
                for n, i in enumerate(order):
                    m.observe(str(i), 100 + n, ys[i])
                cards.append(m.decide('end', 'A', 200, 300))
            self.assertEqual(cards[0], cards[1])
            self.assertEqual(cards[0], cards[2])

    def test_incremental_equals_full_replay(self):
        for delivery in ('time', 'late', 'lost'):
            rows, m = series('flip', 5, delivery), self.monitor()
            for t, kind, k, y in events(rows):
                if not kind:
                    m.observe(rows[k][0], t, y)
                    continue
                card = m.decide(rows[k][0], rows[k][1], t, rows[k][4])
                live = m.contexts[card['context']]
                clean = Context(m.p)
                clean.cards = live.cards[:-1]
                clean.arrived = [(r[5], r[2], r[6]) for r in rows
                                 if r[1] == card['context'] and r[5] is not None and r[5] < t]
                self.assertEqual(clean.judge(t), {q: card[q] for q in clean.judge(t)})

    def test_restart_other_process(self):
        rows = series('flip', 7, 'late')
        lines = [encode(dict(op='decide', id=rows[k][0], context=rows[k][1], at=t, due=rows[k][4])
                        if kind else dict(op='outcome', id=rows[k][0], received=t, y=y))
                 for t, kind, k, y in events(rows)]
        whole = [encode(c) for c in drive(self.monitor(), rows)]
        self.assertTrue(any(json.loads(c)['alarms'] for c in whole))
        with TemporaryDirectory() as tmp:
            out = []
            for a, b in ((0, 101), (101, 260), (260, None)):
                out += subprocess.run(
                    [sys.executable, '-B', str(HERE / 'drift07.py'), '--db', tmp + '/память.db'],
                    input='\n'.join(lines[a:b]), text=True, encoding='utf-8',
                    capture_output=True, check=True).stdout.splitlines()
            self.assertEqual(out, whole)
            with self.assertRaises(ValueError):
                Monitor(tmp + '/память.db', H=20)

    def test_journal_rejects_bad_input(self):
        m = self.monitor()
        card = m.decide('a', 'A', 10, 20)
        m.observe('a', 20, 1)
        m.observe('a', 20, 1)
        self.assertEqual(m.decide('a', 'A', 10, 20), card)
        bad = [lambda: m.observe('a', 20, 0), lambda: m.observe('a', 21, 1),
               lambda: m.observe('нет', 30, 1), lambda: m.decide('a', 'B', 10, 20),
               lambda: m.decide('b', 'A', 19, 40), lambda: m.decide('b', 'A', 30, 30),
               lambda: m.decide('', 'A', 30, 40), lambda: m.decide('b', 'A', 30.0, 40)]
        for call in bad:
            self.assertRaises(ValueError, call)
        m.decide('b', 'A', 30, 40)
        self.assertRaises(ValueError, m.observe, 'b', 39, 1)
        self.assertRaises(ValueError, m.observe, 'b', 40, True)
        rows = m.db.execute('SELECT COUNT(*) FROM log').fetchone()[0]
        self.assertEqual(rows, 4)                 # модель, две карточки, один исход
        self.assertEqual(m.decide('c', 'A', 50, 60)['n'], 1)
        self.assertEqual(m.contexts['A'].memory, [1])   # повтор не посчитан дважды

    def test_card_is_immutable(self):
        m = self.monitor()
        first = feed(m, [1] * 10)
        first[3]['answer'] = 'подмена'
        self.assertNotEqual(m.recall(first[3]['id']), first[3])
        before = m.recall(first[9]['id'])
        feed(m, [0] * 10, start=10 * DAY)
        self.assertEqual(m.recall(first[9]['id']), before)

    def test_break_relearn_and_old_forecasts(self):
        m = self.monitor()
        cards = feed(m, [1] * 20 + [0] * 12)
        self.assertEqual(cards[19]['answer'], 1)
        trip = next(i for i, c in enumerate(cards) if c['segment'])
        self.assertEqual((cards[trip]['n'], cards[trip]['answer'], cards[trip]['why']),
                         (0, None, 'few'))
        self.assertEqual(cards[trip]['alarms'], 1)
        self.assertEqual(cards[-1]['answer'], 0)
        # Прогнозы старого правила с исходом после тревоги не вызывают вторую тревогу.
        m = self.monitor()
        feed(m, [1] * 20)
        for i in range(8):
            m.decide(f'q{i}', 'A', 20 * DAY + i, 21 * DAY)
        for i in range(8):
            m.observe(f'q{i}', 21 * DAY + i, 0)
        last = m.decide('end', 'A', 22 * DAY, 23 * DAY)
        self.assertEqual((last['alarms'], last['wealth']), (1, 1.0))

    def test_pause_and_blindness(self):
        m = self.monitor()
        self.assertEqual(feed(m, [1] * 10)[-1]['why'], 'published')
        back = feed(m, [1] * 5, start=100 * DAY)
        self.assertEqual([c['why'] for c in back], ['stale'] * 3 + ['published'] * 2)
        self.assertEqual(back[0]['guess'], 1)
        m = self.monitor()
        lost = feed(m, [1] * 10 + [None] * 4)
        self.assertEqual([c['why'] for c in lost[10:]], ['published'] * 3 + ['blind'])

    def test_bet_is_fair_against_stated_confidence(self):
        def factor(c, y):
            ctx = Context(dict(DEFAULTS, H=float('inf')))
            ctx.cards = [dict(guess=1, segment=None, confidence=c, id='x')]
            ctx.known = {0: y}
            ctx.step(0)
            return ctx.wealth
        for c in range(501, 1000):
            up, down = factor(c, 1), factor(c, 0)
            self.assertAlmostEqual(c / 1000 * up + (1 - c / 1000) * down, 1)
            for p in range(c, 1001, 7):
                self.assertLessEqual(p / 1000 * up + (1 - p / 1000) * down, 1 + 1e-9)

    def test_counts_add_up_and_explained(self):
        for scene, delivery in [(s, 'time') for s in lab07.SCENES] + lab07.DELIVERY:
            rows = series(scene, 11, delivery)
            for cards in simulate(rows, DEFAULTS).values():
                g = lab07.grade(scene, rows, cards)
                self.assertEqual(g['right_all'] + g['wrong_all'] + g['held_all'], 240)
                self.assertEqual(g['right'] + g['wrong'] + g['held'], 120)
            for c in drive(self.monitor(), rows):
                self.assertTrue(explain(c))
                self.assertEqual(c['answer'] is not None, c['why'] == 'published')

    def test_stream_and_blind_score(self):
        cmd = [sys.executable, '-B', str(HERE / 'lab07.py')]
        with TemporaryDirectory() as tmp:
            s = subprocess.run(cmd + ['stream', 'flip', '3'], capture_output=True, check=True)
            cards = subprocess.run([sys.executable, '-B', str(HERE / 'drift07.py')],
                                   input=s.stdout + b'{"op":"outcome","id":"A0","received":1,"y":0}\n',
                                   capture_output=True, check=True).stdout
            self.assertIn('error', json.loads(cards.splitlines()[-1]))
            self.assertNotIn(b'"y"', b''.join(x for x in s.stdout.splitlines() if b'decide' in x))
            Path(tmp, 't').write_bytes(s.stderr)
            Path(tmp, 'c').write_bytes(cards)
            got = json.loads(subprocess.run(cmd + ['score', tmp + '/t', tmp + '/c'],
                                            capture_output=True, check=True).stdout)
        rows = series('flip', 3)
        g = lab07.grade('flip', rows, simulate(rows, DEFAULTS)['drift07'])
        self.assertEqual([got[k] for k in ('right', 'wrong', 'held', 'no_card')],
                         [g['right_all'], g['wrong_all'], g['held_all'], 0])

    def test_brain06_core_and_guard_control(self):
        """Настоящие карточки BRAIN-06 на ядре SCR-005: контроль совпадает, контексты стыкуются."""
        if core_path is None:
            self.skipTest('нужен путь к path6h.py')
        from experiment06 import episode, settle
        from hyp01 import load_core
        from reliability06 import SelectiveBrain
        k = load_core(core_path)
        b, m = SelectiveBrain(k, ':memory:'), self.monitor()
        self.addCleanup(b.close)
        guard = {'high': lab07.Guard06(), 'regular': lab07.Guard06()}
        rng, alarms, used = Random(6), 0, {'high': 0, 'regular': 0}
        for i in range(64):
            high = bool(i % 2)
            at, stream = episode(k, i, high, 1 if i % 4 < 2 else -1)
            card = b.decide(f'sim-{i}', at, stream)
            g = card['group']
            mine = m.decide(f'sim-{i}', g, at, at + HORIZON)
            alarms = max(alarms, mine['alarms'])
            expect = {None: 'unknown', 1: 'continue', 0: 'no_continuation'}[guard[g].judge(at)]
            self.assertEqual(expect, card['answer'])
            good = high ^ (high and i >= 32)
            y = settle(b, card, int(good) if rng.random() < .95 else int(not good))
            guard[g].arrived.append((at + HORIZON, used[g], y))
            used[g] += 1
            m.observe(f'sim-{i}', at + HORIZON, y)
        self.assertEqual(alarms, 1)
        self.assertEqual(m.contexts['regular'].alarms, 0)


if __name__ == '__main__':
    if len(sys.argv) > 1 and not sys.argv[1].startswith('-'):
        core_path = Path(sys.argv.pop(1)).resolve()
    unittest.main()
