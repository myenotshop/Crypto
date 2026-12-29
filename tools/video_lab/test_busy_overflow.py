"""V100. Synthetic diagnostics. For bench, put V99 blink_busy.py in original.py."""
from collections import Counter
from time import perf_counter
import unittest
from itertools import combinations

from test_busy_extent import LABEL, render, read, codec, busy


def hit(item, box):
    return box is not None and all(abs(a-b) <= 2 for a, b in zip(item['box'], box))


def matrix():
    for k in range(3):
        for level in (-61, 67):
            a = render([LABEL], k, level)
            for width in (0, 56, 112):
                icons = [(40+i, 4+j, 68+i, 20+j) for i in range(0, width, 36)
                         for j in (0, 24, 48)]
                for x in (161, 162):
                    for y in (83, 84):
                        box = (x, y, x+14, y+16)
                        yield str(width), a, render(icons+[box], k, level), box
            panel = [(48+i, 6+j, 62+i, 22+j) for i in range(0, 100, 18)
                     for j in range(0, 80, 20)]
            for tag, box in [('inside', panel[-1]), ('absent', None),
                             ('edge', (178, 96, 192, 112)), ('touch', (152, 26, 166, 42))]:
                yield tag, a, render(panel+([box] if box else []), k, level), box


class Overflow(unittest.TestCase):
    def test_matrix(self):
        old = new = 0
        for tag, a, c, box in matrix():
            q = read(a, c, a, LABEL)['busy']
            shown = q['places']+q['separate']
            self.assertLessEqual(len(q['separate']), 8)
            if not q['more']:
                self.assertFalse(q['separate'] or q['separate_more'])
            for p, r in combinations(shown+q['set_aside'], 2):
                x, y, u, v = p['box']
                i, j, m, n = r['box']
                self.assertTrue(u <= i or m <= x or v <= j or n <= y)
            if tag in ('56', '112'):
                old += any(hit(p, box) for p in q['places'])
                new += any(hit(p, box) for p in shown)
            if tag == 'absent':
                self.assertTrue(q['separate_more'])
                self.assertEqual(len(shown), 16)
        self.assertEqual(old, 24)
        self.assertGreater(new, old)

    def test_indistinguishable(self):
        # Assign each of 30 identical icons the role of the true mark in turn.
        icons = [(50+18*i, 6+21*j, 64+18*i, 22+21*j)
                 for i in range(6) for j in range(5)]
        a = render([LABEL], 2)
        q = read(a, render(icons, 2), a, LABEL)['busy']
        shown = q['places']+q['separate']
        self.assertTrue(q['separate_more'])
        self.assertEqual(sum(any(hit(p, b) for p in shown) for b in icons), 16)

    def test_boundaries(self):
        for count in (8, 9, 16, 17):
            boxes = [(44+20*i, 4+22*j, 58+20*i, 20+22*j)
                     for j in range(4) for i in range(6)]
            a, c = render([LABEL]), render(boxes[:count])
            q = read(a, c, a, LABEL)['busy']
            self.assertEqual((q['more'], len(q['separate']), q['separate_more']),
                             (count > 8, min(count-8, 8), count > 16))
        bad = a[:-1]+bytes([a[-1]^64])
        q = read(a, c, bad, LABEL)['busy']
        self.assertFalse(q['searched'] or q['separate'] or q['separate_more'])
        self.assertNotIn('busy', read(a, None, a, LABEL))


def bench():
    import original
    cases = list(matrix())
    for crf in (None, 27, 34):
        frames = [v for _, a, c, _ in cases for v in (a, c)]
        if crf:
            frames = codec(frames, crf)
        stats = {}
        elapsed = Counter()
        for (tag, _, _, box), a, c in zip(cases, frames[::2], frames[1::2]):
            row = stats.setdefault(tag, Counter())
            for kind, module, limit in [('base', original, 8), ('long', original, 16),
                                        ('sparse', busy, 8)]:
                start = perf_counter()
                try:
                    module.LIMIT = limit
                    data = read(a, c, a, LABEL, module)
                finally:
                    module.LIMIT = 8
                elapsed[kind] += perf_counter()-start
                q = data['busy']
                shown = q['places'] + q.get('separate', [])
                row[kind] += int(any(hit(p, box) for p in shown))
                row[kind+'_missbox'] += sum(not hit(p, box) for p in shown)
                if kind == 'base':
                    baseline = data
                if kind == 'sparse':
                    row['hidden'] += q.pop('separate_more')
                    q.pop('separate')
                    assert data == baseline
                    row['skip'] += not q['searched']
        print(crf, elapsed)
        for tag, values in stats.items():
            print(tag, dict(values))


if __name__ == '__main__':
    bench()
