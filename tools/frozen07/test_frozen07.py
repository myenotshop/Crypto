"""python3 -B test_frozen07.py ЗАКРЕПЛЁННОЕ — механика FROZEN07 и стенда."""
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from random import Random

import frozen07 as f
import lab07f as lab

DAY = f.DAY
P = dict(mode='ladder', z=0.5, H=20, Hw=5, alts=[500], mute=True)


def drive(ys, m=None, skip=(), start=0, ctx='a', **params):
    """Один эпизод в сутки, исход через час."""
    m = m or f.Monitor(**{**P, **params})
    cards = []
    for j, y in enumerate(ys, start):
        cards.append(m.decide(f'{ctx}{j}', ctx, j * DAY, j * DAY + 3_600_000))
        if j not in skip:
            m.observe(f'{ctx}{j}', j * DAY + 3_600_000, y)
    return m, cards


class Claim(unittest.TestCase):
    def test_written_before_outcomes_and_never_changes(self):
        m, cards = drive([1] * 40)
        made = [c for c in cards if c['claim']]
        self.assertGreater(len(made), 1)                   # исходное и усиленные
        self.assertEqual(made[0]['claim'], dict(id='a6', guess=1, p0=800, n=6))
        self.assertEqual(made[0]['confidence'], 800)
        p0 = [c['claim']['p0'] for c in made]
        self.assertEqual(p0, sorted(set(p0)))
        drive([0] * 30, m, start=40)
        self.assertEqual([m.recall(c['id']) for c in cards], cards)

    def test_first_claim_support_is_exact_window_after_long_warmup(self):
        for mode in ('first', 'ladder'):
            with tempfile.TemporaryDirectory() as d:
                path = str(Path(d) / 'history.db')
                m = f.Monitor(path, mode=mode)
                _, cards = drive([0, 1] * 15 + [1] * 20, m)
                made = next(c for c in cards if c['claim'])
                self.assertEqual(made['id'], 'a41')
                self.assertEqual((made['n'], made['yes'], made['confidence']), (20, 16, 750))
                self.assertEqual(made['claim']['n'], made['n'])
                self.assertEqual(made['claim']['p0'], made['confidence'])
                m.close()
                m = f.Monitor(path, mode=mode)
                self.assertEqual(m.recall(made['id']), made)
                m.close()

    def test_legacy_claim_support_schema_is_not_silently_mixed(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / 'old.db')
            f.Monitor(path).close()
            with sqlite3.connect(path) as db:
                db.execute("UPDATE log SET body=replace(body,'frozen07/2','frozen07/1') WHERE kind='model'")
            with self.assertRaises(ValueError):
                f.Monitor(path)

    def test_estimate_falls_but_claim_stays(self):
        m, _ = drive([1] * 7)
        before = m.recall('a6')
        ctx = m.contexts['a']
        m.decide('b', 'a', 7 * DAY, 8 * DAY)
        first = ctx.trials[0]
        _, cards = drive([0, 1, 0], m, start=9)
        self.assertLess(m.decide('z', 'a', 13 * DAY, 14 * DAY)['confidence'], 800)
        self.assertEqual(first.claim['p0'], 800)
        self.assertEqual(m.recall('a6'), before)

    def test_recall_is_a_copy(self):
        m, _ = drive([1] * 8)
        got = m.recall('a6')
        got['claim']['p0'] = 1
        self.assertEqual(m.recall('a6')['claim']['p0'], 800)
        self.assertEqual(m.contexts['a'].trials[0].claim['p0'], 800)

    def test_score_by_hand(self):
        m, _ = drive([1] * 6 + [0, 1, 0], mode='first', H=1000, Hw=1000)
        c = m.decide('z', 'a', 9 * DAY, 10 * DAY)
        # 0: 0.5/0.2 = 2.5; 1: 2.5*0.625 = 1.5625; 0: *2.5
        self.assertAlmostEqual(c['score'], 3.90625, places=5)

    def test_alarm_is_recorded_once_and_restarts_memory(self):
        _, cards = drive([1] * 30 + [0] * 12)
        hit = [c for c in cards if c['alarm']]
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0]['segment'], hit[0]['alarm']['trigger'])
        self.assertEqual(hit[0]['n'], 0)
        self.assertGreaterEqual(hit[0]['alarm']['score'], P['H'])
        self.assertTrue(all(c['alarms'] == 1 for c in cards[cards.index(hit[0]):]))
        again = [c for c in cards if c['claim'] and c['at'] > hit[0]['at']]
        self.assertEqual(again[0]['claim']['guess'], 0)    # новое правило — новая запись

    def test_warning_mutes_only_block_policy(self):
        ys = [1] * 30 + [0, 0]
        for mute in (True, False):
            m, _ = drive(ys, H=1000, mute=mute)
            c = m.decide('z', 'a', 32 * DAY, 33 * DAY)
            self.assertTrue(c['warning'])
            self.assertEqual(c['answer'], None if mute else 1)


class Outcomes(unittest.TestCase):
    def test_counted_once_after_due_and_strictly_before_decision(self):
        m, _ = drive([1] * 6)
        m.decide('x', 'a', 6 * DAY, 7 * DAY)
        with self.assertRaises(ValueError):
            m.observe('x', 7 * DAY - 1, 0)
        m.observe('x', 7 * DAY, 0)
        m.observe('x', 7 * DAY, 0)                         # повтор доставки
        with self.assertRaises(ValueError):
            m.observe('x', 7 * DAY, 1)
        same = m.decide('y', 'a', 7 * DAY, 8 * DAY)        # тот же миг ещё не известен
        self.assertEqual((same['n'], same['score']), (6, 1.0))
        later = m.decide('w', 'a', 7 * DAY + 1, 8 * DAY)
        self.assertEqual((later['n'], later['score']), (7, 2.5))
        self.assertEqual(m.contexts['a'].trials[0].used, 1)
        self.assertEqual(m.decide('v', 'a', 7 * DAY + 2, 8 * DAY)['score'], 2.5)

    def test_outcome_older_than_claim_does_not_judge_it(self):
        m, cards = drive([0] + [1] * 8, skip=(0,), mode='first')
        self.assertIsNotNone(cards[7]['claim'])
        before = m.decide('y', 'a', 9 * DAY, 10 * DAY)
        m.observe('a0', 9 * DAY + 1, 0)
        after = m.decide('z', 'a', 9 * DAY + 2, 10 * DAY)
        self.assertEqual(after['score'], before['score'])
        self.assertEqual(after['n'], before['n'] + 1)      # но текущая оценка его учла

    def test_missing_is_not_a_refutation(self):
        ys = [1] * 20 + [0] * 20
        _, cards = drive(ys, skip=range(20, 40))
        self.assertFalse(any(c['alarm'] or c['warning'] for c in cards))
        self.assertEqual(cards[-1]['why'], 'blind')
        self.assertGreaterEqual(cards[-1]['unknown'], 19)
        _, full = drive(ys)
        self.assertTrue(any(c['alarm'] for c in full))

    def test_simultaneous_outcome_is_kept_for_the_next_decision(self):
        m, _ = drive([1] * 6)
        for k in 'xy':
            m.decide(k, 'a', 6 * DAY, 6 * DAY + 5)
        m.observe('x', 6 * DAY + 5, 0)
        m.observe('y', 6 * DAY + 6, 0)
        self.assertEqual(m.decide('z', 'a', 6 * DAY + 6, 8 * DAY)['n'], 7)
        self.assertEqual(m.decide('w', 'a', 6 * DAY + 7, 8 * DAY)['n'], 8)

    def test_late_outcomes_give_the_score_of_decision_order(self):
        """Счёт сверяется с отдельным расчётом по определению из плана."""
        for seed in range(60):
            r = Random(seed)
            m, _ = drive([1] * 5 + [0, 1, 1, 1], skip=(5,), mode='first', H=1e300, Hw=1e300)
            claim = next(c for c in m.contexts['a'].cards if c['claim'])
            self.assertEqual(claim['id'], 'a7')
            m2, _ = drive([1] * 5, mode='first', H=1e300, Hw=1e300)
            truth = {7: 1, 8: 1}
            pending = [(5, 0)]                              # старше утверждения
            for j in range(9, 30):
                now = j * DAY
                m.decide(f'a{j}', 'a', now, now + 1)
                pending.append((j, int(r.random() < .5)))
                r.shuffle(pending)
                for _ in range(r.randrange(3)):
                    if pending:
                        i, y = pending.pop()
                        now += 1
                        m.observe(f'a{i}', now, y)
                        if i >= 7:
                            truth[i] = y
                got = m.decide(f'z{j}', 'a', now + 1, now + 2)['score']
                want, p0 = 1.0, claim['claim']['p0'] / 1000
                for i in sorted(truth):
                    want = max(want, 1) * (.5 / p0 if truth[i] else .5 / (1 - p0))
                self.assertAlmostEqual(got, want, delta=1e-5 * max(1, want))

    def test_previous_episode_arriving_after_the_claim_does_not_judge_it(self):
        m, _ = drive([1] * 6 + [0], skip=(4, 6), mode='first')
        m.observe('a4', 6 * DAY + 7_200_000, 1)
        self.assertIsNotNone(m.decide('a7', 'a', 7 * DAY, 8 * DAY)['claim'])
        m.observe('a6', 7 * DAY + 1, 0)                    # решён прямо перед утверждением
        c = m.decide('z', 'a', 7 * DAY + 2, 8 * DAY)
        self.assertEqual((c['n'], c['score']), (7, 1.0))
        m.observe('z', 8 * DAY, 1)
        m.decide('q', 'a', 8 * DAY + 1, 9 * DAY)
        m.observe('a7', 8 * DAY + 2, 1)                    # перестановка запускает пересчёт
        self.assertEqual(m.decide('w', 'a', 8 * DAY + 3, 9 * DAY)['score'], 0.625)

    def test_mirrored_stream_gives_mirrored_cards(self):
        r = Random(1)
        ys = [int(r.random() < (.9 if j < 30 else .3)) for j in range(60)]
        _, a = drive(ys)
        _, b = drive([1 - y for y in ys])
        flip = lambda g: None if g is None else 1 - g
        self.assertTrue(any(c['alarm'] for c in a))
        for x, y in zip(a, b):
            self.assertEqual((x['answer'], x['confidence'], x['score'], x['alarm']),
                             (flip(y['answer']), y['confidence'], y['score'], y['alarm']))

    def test_long_success_does_not_protect_from_refutation(self):
        """Накопленные удачи не дают запаса: счёт не опускается ниже 1."""
        for good in (8, 60):
            _, cards = drive([1] * good + [0] * 8, mode='first')
            hit = next(j for j, c in enumerate(cards) if c['alarm'])
            self.assertEqual(hit - good, 4)                 # 2.5 ** 4 = 39 >= 20

    def test_arrival_order_does_not_matter(self):
        for seed in range(40):
            r = Random(seed)
            ys = [int(r.random() < (.9 if j < 14 else .5)) for j in range(24)]
            finals = []
            for shuffle in range(3):
                m, _ = drive([1] * 8)
                for j, y in enumerate(ys):
                    m.decide(f'q{j}', 'a', 8 * DAY + j, 9 * DAY)
                order = list(range(24))
                Random(shuffle).shuffle(order)
                for k, j in enumerate(order):
                    m.observe(f'q{j}', 9 * DAY + k, ys[j])
                finals.append(m.decide('z', 'a', 10 * DAY, 11 * DAY))
            self.assertEqual(finals[0], finals[1])
            self.assertEqual(finals[0], finals[2])

    def test_late_outcome_never_rewrites_a_recorded_alarm(self):
        m, cards = drive([1] * 20 + [1] + [0] * 6, skip=(20,))
        m.decide('y', 'a', 27 * DAY, 28 * DAY)
        old = [m.recall(c['id']) for c in cards]
        self.assertTrue(any(c['alarm'] for c in old))
        m.observe('a20', 27 * DAY + 1, 1)
        after = m.decide('z', 'a', 27 * DAY + 2, 28 * DAY)
        self.assertEqual(after['alarms'], 1)
        self.assertEqual([m.recall(c['id']) for c in cards], old)


class Stream(unittest.TestCase):
    def play(self, rows, path=':memory:', reopen=0):
        m, out = f.Monitor(path, **P), []
        for k, (t, outcome, e) in enumerate(lab.feed(rows)):
            if reopen and k % reopen == 0:
                m.close()
                m = f.Monitor(path, **P)
            if outcome:
                m.observe(e.id, t, e.y)
            else:
                out.append(m.decide(e.id, e.ctx, e.at, e.due))
        m.close()
        return out

    def test_restart_and_replay(self):
        for scene, delivery in (('flip', 'late'), ('loss', 'hidden')):
            rows = lab.series(scene, delivery, 30001)[:360]
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual(self.play(rows), self.play(rows, str(Path(d) / 'j.db'), 37))

    def test_restart_with_other_thresholds_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path = str(Path(d) / 'j.db')
            f.Monitor(path, **P).close()
            with self.assertRaises(ValueError):
                f.Monitor(path, **{**P, 'H': 8})

    def test_future_and_other_contexts_do_not_leak(self):
        rows = lab.series('loss', 'late', 30002)
        base = self.play(rows)
        cut = rows[380].at
        changed = [replace(r, y=1 - r.y) if r.got is None or r.got >= cut else r for r in rows]
        k = sum(r.at <= cut for r in rows)
        self.assertEqual(base[:k], self.play(changed)[:k])
        self.assertNotEqual(base, self.play(changed))
        other = [replace(r, y=1 - r.y) if r.ctx == 'A' else r for r in rows]
        self.assertEqual([c for c in base if c['context'] != 'A'],
                         [c for c in self.play(other) if c['context'] != 'A'])

    def test_bad_input(self):
        m, _ = drive([1])
        for bad in (lambda: m.decide('n', 'a', 0, DAY), lambda: m.decide('n', 'a', 5 * DAY, 5 * DAY),
                    lambda: m.decide('n', '', 5 * DAY, 6 * DAY), lambda: m.observe('no', 5 * DAY, 1),
                    lambda: m.decide('a0', 'b', 0, 3_600_000), lambda: f.Monitor(speed=1)):
            with self.assertRaises(ValueError):
                bad()


class Bench(unittest.TestCase):
    def test_same_estimate_as_drift07_until_first_alarm(self):
        """Без тревог и предупреждений ответы совпадают с DRIFT07 без детектора."""
        for delivery in ('time', 'late', 'random'):
            rows = lab.series('soften', delivery, 30003)
            mine = lab.run_monitor(rows, f.Monitor(**{**P, 'H': 1e300, 'Hw': 1e300}))
            ref = lab.run_monitor(rows, lab.Drift(H=1e300))
            self.assertEqual([(c['answer'], c['conf'], c['why']) for c in mine.values()],
                             [(c['answer'], c['conf'], c['why']) for c in ref.values()])

    def test_context_a_alone_gives_the_same_cards(self):
        params = dict(chosen={**P, 'mode': 'first'}, other=dict(P))
        params['chosen'].pop('mute')
        for delivery in ('time', 'hidden'):
            full = lab.run_all(lab.series('flip', delivery, 30006), params)
            alone = lab.run_all(lab.series('flip', delivery, 30006, 'A'), params)
            for m in lab.METHODS:
                self.assertEqual({k: v for k, v in full[m].items() if k[0] == 'A'}, alone[m])

    def test_old_alarm_does_not_confirm_new_change(self):
        rows = lab.series('loss', 'time', 30004, 'A')
        card = {e.id: dict(answer=None, conf=0, warning=False, alarm=None if e.j < 70 else rows[69].at)
                for e in rows}
        self.assertIsNone(lab.measure(rows, card, 80, 'loss')['delay'])
        for e in rows[85:]:
            card[e.id]['alarm'] = rows[84].at
        self.assertEqual(lab.measure(rows, card, 80, 'loss')['delay'], 5)

    def test_full_truth_denominator(self):
        rows = lab.series('loss', 'hidden', 30005, 'A')
        r = lab.measure(rows, lab.run_monitor(rows, f.Monitor(**P)), 80, 'loss')
        self.assertEqual((r['first30']['n'], r['half']['n']), (30, 80))
        self.assertLessEqual(r['half']['seen'], r['half']['said'])

    def test_seeds_are_new_and_disjoint(self):
        used = {*range(1000, 1040), *range(7000, 9200), *range(23000, 23080)}
        self.assertFalse(used & {*lab.TRAIN, *lab.HOLD})
        self.assertFalse({*lab.TRAIN} & {*lab.HOLD})


if __name__ == '__main__':
    sys.argv[1:] = sys.argv[2:]
    unittest.main(warnings='ignore')
