"""Synthetic YUV420 controls for the optional V105 hint. No review credit."""
from collections import Counter
from time import perf_counter
import unittest

import numpy as np
from test_busy_sparse import W, H, STRIDE, SITE, LONE, cases, codec, hits, busy

OTHER = (192, 112)


def scene(points, amplitude=55, seed=410, channel=0, width=16):
    rng = np.random.default_rng(seed)
    planes = [np.full((H//z, W//z), base, 'u1') for z, base in zip((1, 2, 2), (86, 128, 128))]
    y = planes[0]
    y[:] = rng.integers(82, 91, y.shape)
    y[:, 8::13] = 40
    y[5::17] = 114
    z = 2 if channel else 1
    for x, t in points:
        planes[channel][t//z:(t+16)//z, x//z:(x+width)//z] = (128 if channel else 86)+amplitude
        if channel:
            y[t:t+16, x:x+width] = 86
    return b''.join(p.tobytes() for p in planes)


def read(a, b, ref=None, mode=True, engine=busy, sparse=False):
    inputs = [([(0, 1)], [v]) for v in (a, b, a if ref is None else ref)]
    options = dict(busy_surround=True) if mode else {}
    out = engine.inspect(*inputs, (W, H), 1, {'m': (0, [(*SITE, 52, 68)])},
                         prefer_sparse=sparse, **options)
    assert not out['review_credit']
    row = out['marks']['m'][0]
    q = row['busy']
    assert q['full_review_required']
    assert sum(q['changed_parts'].values()) == row['changed_samples']
    return row


def check(a, b, reference=None, sparse=False):
    start = perf_counter()
    old = read(a, b, mode=False, sparse=sparse)
    mid = perf_counter()
    new = read(a, b, sparse=sparse)
    end = perf_counter()
    if reference:
        assert old == read(a, b, mode=False, engine=reference, sparse=sparse)
    if old != new:
        prev, q = old.pop('busy'), new.pop('busy')
        assert old == new and not prev['searched'] and prev['reasons'] == ['background']
        assert {'background', 'busy_surround'} <= set(q['reasons'])
        assert q['hint'] == 'uncertain' and not (q['set_aside'] or q['separate'] or q['more'])
        assert len(q['places']) <= 1
        assert q['searched'] or q['changed_parts'] == prev['changed_parts']
    else:
        prev, q = old['busy'], new['busy']
    return prev, q, mid-start, end-mid


class Surround(unittest.TestCase):
    def test_compressed_rivals(self):
        rows = list(samples())
        data = codec(b''.join(pair for _, pair in rows), 34, 2)
        for i, (kind, _) in enumerate(rows):
            if kind != 'pair':
                continue
            pos = i*STRIDE*2
            old, new, *_ = check(data[pos:pos+STRIDE], data[pos+STRIDE:pos+2*STRIDE])
            if not old['searched']:
                self.assertFalse(new['places'] or new['set_aside'] or new['separate'])

    def test_limits(self):
        with self.assertRaises(ValueError):
            busy.inspect(None, None, None, None, None, None, busy_surround=1)
        for amplitude, expected in ((18, 0), (26, 1), (61, 1)):
            for channel in (0, 1, 2):
                a, b = [scene([p], amplitude, channel=channel) for p in (SITE, LONE)]
                old, new, *_ = check(a, b)
                self.assertFalse(old['searched'])
                self.assertEqual(len(new['places']), expected if not channel else 1)
                if new['places']:
                    self.assertEqual(new['places'][0]['box'][:2], LONE)

    def test_control(self):
        a, b = scene([SITE]), scene([LONE])
        for i in (0, W*H-1, W*H, STRIDE-1):
            for delta in (1, 16):
                ref = bytearray(a)
                ref[i] ^= delta
                self.assertEqual(read(a, b, bytes(ref)), read(a, b, bytes(ref), False))
                self.assertFalse(read(a, b, bytes(ref))['busy']['searched'])

    def test_veto(self):
        for b in (scene([]), scene([LONE], -45), scene([LONE], width=32),
                  scene([LONE, OTHER])):
            q = check(scene([SITE]), b)[1]
            self.assertFalse(q['places'] or q['set_aside'] or q['separate'])

    def test_occupied_destination(self):
        a = scene([SITE, LONE])
        q = check(a, scene([LONE, OTHER]))[1]
        self.assertFalse(q['places'])
        self.assertIn('possible_rival', q['reasons'])
        self.assertEqual(q['hint'], 'uncertain')

    def test_clipped_ring(self):
        mask = np.zeros((H, W), bool)
        mask[0, :26] = mask[1, :26] = True
        mask[2, :26] = mask[3, :26] = True
        # 26^2 - 18^2 = 352 visible samples, 32 matches.
        self.assertTrue(busy._rare(mask, (0, 0, 16, 16)))
        mask[4, 18:22] = True
        self.assertFalse(busy._rare(mask, (0, 0, 16, 16)))


def samples():
    for seed in range(710, 716):
        for amp, ch in [(18, 0), (29, 0), (68, 0), (44, 2)]:
            def make(points, **kw):
                return scene(points, seed=seed, **kw)
            a = make([SITE], amplitude=amp, channel=ch)
            for typ, pts, w in [('move', [LONE], 16), ('erase', [], 16),
                                ('wide', [OTHER], 32), ('pair', [OTHER, LONE], 16),
                                ('different', [OTHER], 16)]:
                b = make(pts, amplitude=-55 if typ == 'different' else amp, channel=ch, width=w)
                yield typ, a+b


def bench(reference=None):
    for rows, settings in [(list(samples()), [(0, 1), (25, 1), (34, 2)]),
                           (list(cases()), [(31, 1), (36, 1), (38, 1), (36, 2)])]:
        raw = b''.join(pair for _, pair in rows)
        for crf, period in settings:
            data = codec(raw, crf, period) if crf else raw
            stats = Counter()
            for i, (kind, _) in enumerate(rows):
                start = i*STRIDE*2
                a, b = data[start:start+STRIDE], data[start+STRIDE:start+2*STRIDE]
                old, new, t, u = check(a, b, reference)
                stats['old_ms'] += t*1000
                stats['new_ms'] += u*1000
                if old['searched']:
                    stats['unchanged_search'] += 1
                    continue
                targets = [LONE] if kind == 'move' else ([kind, LONE] if type(kind) is tuple else [])
                boxes = [p['box'] for k in ('places', 'set_aside', 'separate') for p in new[k]]
                n = sum(hits(boxes, p) for p in targets)
                stats['targets'] += len(targets)
                stats['hits'] += n
                stats['extra'] += len(boxes)-n
                stats['opened'] += new['searched']
                if targets:
                    stats['with_target_opened'] += new['searched']
                if len(boxes) > n:
                    stats[str(kind)] += len(boxes)-n
                if 'busy_surround' in new['reasons']:
                    stats['trial'] += 1
                    stats['veto'] += int(bool({'extension_veto', 'ambiguous_extent', 'possible_rival'} & set(new['reasons'])))
            print(crf, period, stats)


if __name__ == '__main__':
    bench()
