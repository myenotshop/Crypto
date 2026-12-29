"""Independent V91 acceptance. No media outside temporary synthetic fixtures."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from contextlib import nullcontext
from random import Random

import focus_trace as ft
from test_mark_loss import frame, SIZE, ml
from test_mark_review import render


def box(x):
    return [x, 80, x+8, 88]


def grid(n):
    return [(i/25, (i+1)/25) for i in range(n)]


def event(i, x, power=16):
    return (*grid(i+1)[i], [(power, box(x))])


def one(events, start, labels, runs=(), count=100, **kw):
    return ft.trace(grid(100), count, events, runs, [], {'a': (start, labels)},
                    **kw)['marks']['a']


class Trace(TestCase):
    def test_real_windows(self):
        for x, power, expected in [(96, 15, 'peak'), (96, 16, 'peak'),
                                    (96, 17, 'kept'), (100, 15, 'kept')]:
            events = []
            for i, (pos, p) in enumerate([(80, 16), (x, power)]):
                row = ml.explain(frame((pos, 80, p)), frame(), SIZE, box(pos))
                self.assertEqual(row['gate'], 'reached')
                events.append((*grid(2)[i], row['hits']))
            mark = one(events, 1, [box(x)], gates={'a': ['reached']})
            self.assertEqual(mark['states'], {expected: 1})
            self.assertEqual(mark['verdict'], 'exact' if expected == 'kept' else 'replay_only')

    def test_exhaustion(self):
        events = [event(2*i, 80) for i in range(25)]
        mark = one(events, 46, [box(80)]*3)
        self.assertEqual(mark['states'], {'kept': 1, 'not_reached': 1, 'limit': 1})
        self.assertTrue(mark['mixed'])
        self.assertEqual(one(events, 48, [box(80)])['verdict'], 'replay_only')
        self.assertEqual(one(events, 48, [box(80)])['frames'][0]['hits'][0]['rank'], 25)
        far = events[:-1]+[event(70, 80, 9)]
        self.assertEqual(one(far, 70, [box(80)])['verdict'], 'absent')
        self.assertEqual(one(far+[event(71, 96, 10)], 70, [box(80)])['states'],
                         {'peak+limit': 1})

    def test_motion_and_missing(self):
        labels = [box(48+8*i) for i in range(5)]
        events = [event(i, b[0], 12+i) for i, b in enumerate(labels)]
        self.assertEqual(one(events, 0, labels)['states'], {'kept': 5})
        gap = events[:2]+events[3:]+[event(i, 160, 40) for i in range(8, 54, 2)]
        self.assertEqual(one(gap, 0, labels)['states'], {'kept': 2, 'not_reached': 1, 'limit': 2})
        self.assertEqual(one(events, 0, labels[:4]+[None])['verdict'], 'unknown')
        self.assertEqual(one([], 5, labels, count=6)['verdict'], 'unknown')

    def test_contact_and_runs(self):
        self.assertEqual(one([event(0, 80)], 0, [box(88)])['states'], {'not_reached': 1})
        self.assertEqual(one([event(0, 80)], 0, [box(87)])['verdict'], 'exact')
        runs = [[0., .08, 10., box(80)]]
        for labels, want in [([box(80)], 'unknown'), ([box(80)]*2, 'exact'),
                             ([box(88)]*2, 'replay_only')]:
            self.assertEqual(one([], 0, labels, runs)['verdict'], want)
        self.assertFalse(one([event(0, 80)], 1, [box(80)], runs)['exact'])

    def test_multiple_and_tail(self):
        events = [(0., .04, [(21, box(40)), (16, box(88))]), event(1, 88, 19)]
        marks = {'left': (0, [box(40)]), 'right': (0, [box(88)]),
                 'partial': (1, [box(88), box(88)])}
        r = ft.trace(grid(4), 2, events, [], [[0., .04]], marks)
        self.assertEqual(r['marks']['left']['exact'], [1])
        self.assertEqual(r['marks']['right']['states'], {'peak': 1})
        self.assertTrue(r['marks']['right']['frames'][0]['crowded_s'])
        self.assertEqual(r['marks']['partial']['exact'], [2])
        self.assertFalse(r['marks']['partial']['complete'])
        self.assertEqual(r['focus']['unmeasured_s'], [[.08, .16]])

    def test_v87_spill(self):
        events = [event(2*i, 40) for i in range(24)]
        runs = [[0., .04, 30., box(40)], [.08, .16, 40., box(100)],
                [.4, 1.2, 18., box(80)]]
        r = ft.trace(grid(100), 100, events, runs, [], {})
        self.assertEqual(r['focus']['overflow_s'], [[.08, .16]])
        self.assertEqual(len(r['focus']['doubts_s']), 3)

    def test_drift(self):
        args = (grid(8), 5, [event(1, 40)], [], [], {'m': (1, [box(40)])})
        result = ft.trace(*args)['focus']
        for k in ('places', 'unmeasured_s', 'crowded_s', 'overflow_s', 'doubts_s',
                  'overloaded', 'review_credit', 'shortlist_s'):
            with self.assertRaises(ValueError):
                ft.trace(*args, observed={**result, k: None})
        with self.assertRaises(ValueError):
            ft.trace(*args, gates={'m': ['limit']})
        with self.assertRaises(ValueError):
            one([event(2, 40), event(1, 40)], 1, [box(40)])
        with self.assertRaises(ValueError):
            one([], 1, [box(40)], [[0., .07, 20, box(40)]])

    def test_oracle(self):
        rng = Random(9101)
        for _ in range(300):
            events = []
            for i, (a, b) in enumerate(grid(32)):
                hits = [(rng.randrange(7, 20), box(x))
                        for x in rng.sample(range(0, 128, 16), rng.randrange(5))]
                if hits:
                    events.append((a, b, hits))
            labels = [box(rng.randrange(120)) for _ in range(32)]
            got = one(events, 0, labels)
            order = ft.ct._focus_order(events, [], [], 4.)
            want = any(abs(labels[round(p['peak_s']*25)][0]-p['box'][0]) < 8
                       for p in order['places'])
            self.assertEqual(got['verdict'] == 'exact', want)

    def test_raw_review(self):
        for shift in (16, 17):
            with patch.object(ft.ct, 'detail_reader', side_effect=[
                    nullcontext([frame((40, 80, 20)), frame((40+shift, 80, 60))].__getitem__),
                    nullcontext(lambda i: frame())]):
                m = ft.review(['a', 'b'], grid(2), SIZE, 2, {'m': (0, [box(40)])})
                # Real windows use a 4-pixel grid.
                self.assertEqual(m['marks']['m']['verdict'], 'replay_only')

    def test_codec(self):
        with TemporaryDirectory() as root:
            src, cut, control = [Path(root)/(n+'.mp4') for n in ('src', 'cut', 'control')]
            for path, k, crf in [(src, 38, 10), (cut, 200, 31), (control, 38, 31)]:
                render(path, k, crf, 29, 2, True, 6)
            for path in (cut, control):
                r = ft.review([path, src], grid(100), (320, 180), 96,
                              {'m': (38, [[29, 27, 35, 33]]*2)})
                self.assertEqual(r['focus']['unmeasured_s'], [[3.84, 4.]])
                self.assertFalse(r['focus']['review_credit'])
                if __name__ == '__main__':
                    m = r['marks']['m']
                    print(path.stem, r['tracks'], r['cutoff'], m['states'], m['verdict'],
                          [h['rank'] for row in m['frames'] for h in row['hits']])


if __name__ == '__main__':
    main()
