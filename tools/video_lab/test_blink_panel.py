"""V96 independent fixtures. Direct execution runs the compressed matrix."""
from collections import Counter
from time import perf_counter
import unittest

import numpy as np
import blink_local
import blink_panel
from test_blink_local import W, H, N, G, check, codec, CLOCK, SIZE

SITE = (16, 16, 32, 28)
DEST = (48, 52, 64, 64)


def scene(k=0, level=52, mode='keep', panel=0, site=SITE):
    raw = np.full(W*H*3//2, 128, 'u1')
    y = raw[:W*H].reshape(H, W)
    p = y if not k else raw[W*H:].reshape(2, H//2, W//2)[k-1]
    z = 2 if k else 1
    y[12:48, 84:132] = 128+panel

    def paint(rect, strength):
        x, top, right, bottom = rect
        p[top//z:bottom//z, x//z:right//z] = 128+strength

    if mode in ('keep', 'half', 'quarter'):
        paint(site, level//{'keep': 1, 'half': 2, 'quarter': 4}[mode])
    if mode in ('move', 'twin', 'both', 'weak', 'opposite'):
        paint(DEST, level//2 if mode == 'weak' else -level if mode == 'opposite' else level)
    if mode == 'both':
        paint((44, 12, 60, 24), level)
    if mode == 'texture':
        y[14:46:2, 86:130] = 86
    return raw.tobytes()


def run(a, b, r):
    result = check([a]*N, [b]*N, [r]*N, SITE, 1, blink_panel)
    assert result['unmeasured'] == N-1 and not result['review_credit']
    return result['marks']['m'][0]


class Panel(unittest.TestCase):
    def test_signed(self):
        for k in range(3):
            for strength in (-48, 52):
                a = scene(k, strength, panel=-26)
                for mode in ('erase', 'move', 'keep', 'half', 'quarter', 'weak',
                             'opposite', 'both', 'texture'):
                    b = scene(k, strength, mode, 54)
                    row = run(a, b, a)
                    self.assertEqual(row['hint'], {'erase': 'flat_no_match',
                                     'move': 'flat_with_match'}.get(mode, 'uncertain'))
                    self.assertEqual(sum(row['changed_parts'].values()),
                                     sum(x != y for x, y in zip(a, b)))
                    if mode == 'move':
                        self.assertEqual(row['matches'], [DEST])
                        self.assertEqual(b, scene(k, strength, 'twin', 54))

    def test_control(self):
        a = scene()
        b = scene(mode='move', panel=54)
        old = np.maximum(np.frombuffer(a, 'u1'), np.frombuffer(
            scene(mode='move'), 'u1')).tobytes()
        self.assertIn('control_frame', run(old, b, a)['panel_reasons'])
        self.assertEqual(run(a, b, scene(mode='erase'))['hint'], 'uncertain')
        self.assertEqual(run(a, b, None)['state'], 'missing')
        self.assertEqual(run(a, a, a)['hint'], 'uncertain')
        with self.assertRaises(ValueError):
            run(a, b[:-1], a)
        with self.assertRaises(ValueError):
            blink_panel.inspect((CLOCK, [a]*N), (CLOCK[::-1], [b]*N),
                                (CLOCK, [a]*N), SIZE, N, {'m': (0, [SITE]*N)})

    def test_indistinguishable(self):
        a = scene()
        b = scene(mode='move')
        old = np.maximum(np.frombuffer(a, 'u1'), np.frombuffer(b, 'u1')).tobytes()
        # Removal beside an existing twin and moving onto it have equal pixels.
        self.assertEqual(run(old, b, old)['hint'], 'flat_no_match')
        faint = scene(level=7, mode='move')
        row = run(a, faint, a)
        self.assertEqual(row['hint'], 'flat_no_match')
        self.assertEqual(row['changed_parts']['rest'], 192)

    def test_edges(self):
        a = scene()
        b = bytearray(scene(mode='erase', panel=54))
        b[-1] += 1
        self.assertEqual(run(a, bytes(b), a)['changed_parts']['rest'], 36*48+1)
        b[-1] += 30
        self.assertEqual(run(a, bytes(b), a)['hint'], 'uncertain')
        mask = np.zeros((24, 24), bool)
        mask[::2, 1] = True
        self.assertIsNone(blink_panel._blocks(mask))


def bench(site, strength):
    stats, times = Counter(), Counter()
    for enc, rate in [('libx264', 20), ('libx264', 34), ('libvpx-vp9', 32)]:
        for k in range(3):
            for level in (strength, -strength):
                a = [scene(k, level, panel=-24, site=site)]*N
                ref = codec(a, enc, rate)
                for mode in ('keep', 'erase', 'move', 'half', 'quarter', 'opposite', 'texture'):
                    trial = a.copy()
                    trial[G] = scene(k, level, mode, 57, site)
                    b = codec(trial, enc, rate)
                    for mod in (blink_local, blink_panel):
                        start = perf_counter()
                        res = check(a, b, ref, site, N, mod)
                        times[mod.__name__] += perf_counter()-start
                        assert not res['review_credit']
                        rows = res['marks']['m']
                        if mod is blink_local:
                            stats['old', mode] += int(rows[G]['state'] == 'candidate')
                            continue
                        for i, row in enumerate(rows):
                            actual = np.count_nonzero(np.frombuffer(b[i], 'u1') !=
                                                      np.frombuffer(ref[i], 'u1'))
                            assert sum(row['changed_parts'].values()) == actual
                            stats[mode if i == G else 'other', row['hint']] += 1
                            if row['hint'] == 'flat_with_match':
                                assert row['matches'] == [DEST]
    print(site, stats, times)


if __name__ == '__main__':
    bench(SITE, 52)
    bench((20, 32, 36, 44), 38)
