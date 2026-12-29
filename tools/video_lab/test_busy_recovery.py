"""V106. In-memory synthetic YUV420 only. No review credit."""
from collections import Counter
from time import perf_counter
import unittest

import numpy as np
from test_busy_surround import W, H, SITE, STRIDE, codec, read, busy, hits, samples, cases


def field(seed, icons, loss=18):
    y = np.random.default_rng(seed).integers(59, 76, (H, W), dtype='u1')
    y[:, 4::19] = 97
    y[1::11] = 34
    for x, t, value, width, scar in icons:
        y[t:t+16, x:x+width] = value
        if scar:
            y[t+2:t+14:3, x+1:x+width-1] = value-loss
    return y.tobytes() + bytes([128])*(W*H//2)


def matrix(start=16421, left=102, top=94, loss=18):
    for seed in range(start, start+24):
        point = (left+2*(seed%37), top+2*(seed%29))
        v = (148, 186, 221)[seed%3]
        src = (*SITE, v, 16, False)
        rival = (244, 28, v, 16, False)
        mark = (*point, v, 16, seed%2 == 0)
        for kind, first, second in (
                ('move', [src], [mark]), ('gone', [src], []),
                ('pair', [src], [rival, mark]), ('copy', [src], [src, mark]),
                ('swap', [src, rival], [src, mark]),
                ('wrong', [src], [(*point, v-27, 16, False)]),
                ('strip', [src], [(*point, v, 28, True)])):
            yield kind, field(seed, first, loss)+field(seed, second, loss), point if kind == 'move' else None


class Recovery(unittest.TestCase):
    def test_change(self):
        rows = list(matrix())
        kind, pair, point = rows[7]
        a, b = pair[:STRIDE], pair[STRIDE:]
        q = read(a, b)['busy']
        self.assertIn('change_search', q['reasons'])
        self.assertEqual(q['places'][0]['box'][:2], point)
        self.assertFalse(read(a, b, mode=False)['busy']['places'])
        for i in (0, W*H, STRIDE-1):
            c = bytearray(a)
            c[i] ^= 1
            self.assertNotIn('change_search', read(a, b, bytes(c))['busy']['reasons'])

    def test_off_colour_rival(self):
        # An additional 16x16 change can fall just outside the wide mask.
        a = field(28124, [(*SITE, 224, 16, False)])
        b = field(28124, [(244, 28, 224, 16, True)])
        c = field(28124, [(244, 28, 224, 16, True), (105, 131, 200, 16, False)])
        self.assertIn('change_search', read(a, b)['busy']['reasons'])
        self.assertFalse(read(a, c)['busy']['places'])

    def test_reject(self):
        for kind, pair, goal in matrix():
            if goal is None:
                q = read(pair[:STRIDE], pair[STRIDE:])['busy']
                self.assertNotIn('change_search', q['reasons'], kind)


def bench(reference):
    for rows, settings in (
            (list(matrix()), [(0, 1), (34, 3), (36, 2)]),
            (list(matrix(28111, 97, 85, 20)), [(0, 1), (35, 4), (37, 2)]),
            (list(matrix(47553, 121, 73, 17)), [(34, 2), (37, 3)]),
            (list(matrix(68127, 89, 77, 19)), [(34, 3), (37, 2)]),
            ([(k, p, (36, 146) if k == 'move' else None) for k, p in samples()],
             [(0, 1), (25, 1), (34, 2)]),
            ([(k, p, None) for k, p in cases()], [(31, 1), (36, 1), (38, 1), (36, 2)])):
        raw = b''.join(p for _, p, _ in rows)
        for crf, g in settings:
            data = codec(raw, crf, g) if crf else raw
            counts = Counter()
            for n, (kind, _, goal) in enumerate(rows):
                start = n*2*STRIDE
                a, b = data[start:start+STRIDE], data[start+STRIDE:start+2*STRIDE]
                assert read(a, b, mode=False) == read(a, b, mode=False, engine=reference)
                results = {}
                for label, engine in [('old', reference), ('new', busy)][::1-2*(n%2)]:
                    tick = perf_counter()
                    results[label] = row = read(a, b, engine=engine)
                    counts[label+'_ms'] += (perf_counter()-tick)*1000
                    q = row['busy']
                    boxes = [p['box'] for p in q['places']]
                    if goal:
                        counts[label+'_hit'] += hits(boxes, goal)
                        counts[label+'_refused'] += not q['searched']
                        counts[label+'_off'] += len(boxes)-hits(boxes, goal)
                    elif boxes:
                        counts[label+'_'+str(kind)] += len(boxes)
                if results['old'] == results['new']:
                    continue
                prev, curr = results['old'].pop('busy'), results['new'].pop('busy')
                assert results['old'] == results['new']
                assert prev['searched'] and not any(prev[k] for k in
                       ('places', 'set_aside', 'separate', 'more', 'set_aside_more', 'separate_more'))
                assert set(curr['reasons']) == set(prev['reasons']) | {'change_search'}
                assert curr['hint'] == 'uncertain' and curr['searched']
                assert not curr['set_aside'] and not curr['separate']
                boxes = [p["box"] for p in curr["places"]]
                assert len(boxes) == 1 and goal and hits(boxes, goal)
                assert curr['places'][0]['size']['state'] == 'close'
                x, y, r, d = boxes[0]
                assert x >= SITE[0]+16 or y >= SITE[1]+16 or r <= SITE[0] or d <= SITE[1]
                c = bytearray(a)
                c[-1] ^= 1
                assert read(a, b, bytes(c)) == read(a, b, bytes(c), engine=reference)
                counts['recovered'] += 1
            print(len(rows), crf, g, {k: round(v, 1) for k, v in counts.items() if 'ms' in k or
                  k.endswith(('hit', 'refused', 'off', 'recovered', 'copy', 'swap', 'pair', 'strip', 'wrong', 'gone'))})


if __name__ == '__main__':
    unittest.main()
