"""V98. Synthetic tests only. For comparison expose V97 as original.py."""
import unittest
from collections import Counter
from time import perf_counter

from test_blink_busy import draw, read, codec, busy, SIZE, BASE

LABEL = (17, 21, 30, 36)
POS = (125, 57, 138, 72)


def set_sample(data, index, value):
    buf = bytearray(data)
    buf[index] = value
    return bytes(buf)


def sample(strength=60):
    a = draw('source', 0, strength, label=LABEL)
    return set_sample(a, 20*SIZE[0]+17, BASE[0]+11)


class Interior(unittest.TestCase):
    def test_preserve_flags(self):
        a = sample()
        c = draw('on', pos=POS, amplitude=60, label=LABEL)
        c = set_sample(c, 24*SIZE[0]+14, 160)
        row = read(a, c, a, LABEL)
        q = row.pop('busy')
        self.assertEqual(row, read(a, c, a, LABEL, busy.panel))
        self.assertTrue(q['searched'])
        self.assertEqual(q['hint'], 'uncertain')
        self.assertIn('background', q['reasons'])
        self.assertIn('nearby', row['reasons'])
        self.assertGreater(q['changed_parts']['near'], 0)
        self.assertEqual([p['box'] for p in q['places']], [POS])
        for i in (0, -1, 21*SIZE[0]+19):
            for change in (1, 64):
                ref = set_sample(a, i, a[i]^change)
                rejected = read(a, c, ref, LABEL)['busy']
                self.assertFalse(rejected['searched'])
                self.assertFalse(rejected['places'])
                self.assertGreater(rejected['changed_parts']['unsearched'], 0)

    def test_reject(self):
        for strength in (12, 24, 36):
            a = sample(strength)
            c = draw('on', pos=POS, amplitude=strength, label=LABEL)
            self.assertFalse(read(a, c, a, LABEL)['busy']['places'])
        a = sample()
        for pos in ((125, 57, 145, 72), (125, 49, 138, 72), (125, 57, 133, 65)):
            c = draw('on', pos=pos, amplitude=60, label=LABEL)
            self.assertFalse(read(a, c, a, LABEL)['busy']['places'])
        a = set_sample(a, 20*SIZE[0]+18, 180)
        self.assertFalse(read(a, c, a, LABEL)['busy']['searched'])


def bench():
    import original
    for label, pos in [(LABEL, POS), ((20, 22, 34, 34), (108, 46, 122, 58))]:
        cases, frames = [], []
        for k in range(3):
            for amp in (-62, 62, 28):
                for seed in (311, 487, 937):
                    for mode in ('on', 'both', 'off', 'keep', 'erase', 'opposite',
                                 'fade', 'faint', 'larger', 'smaller'):
                        x, y, r, b = pos
                        goal = dict(larger=(x,y,r+8,b+6), smaller=(x,y,r-5,b-5),
                                    off=(52,80,52+r-x,80+b-y)).get(mode, pos)
                        edit = 'on' if mode in ('larger', 'smaller') else mode
                        frames.extend(draw(m, k, amp, seed, goal, label)
                                      for m in ('source', edit))
                        cases.append((mode, goal, amp))
        for crf in (25, 36, 40):
            seq = codec(frames, crf)
            for module in (original, busy):
                tally = Counter()
                start = perf_counter()
                for (mode, goal, amp), a, c in zip(cases, seq[::2], seq[1::2]):
                    q = read(a, c, a, label, module)['busy']
                    if 'interior_search' in q['reasons']:
                        assert q['hint'] == 'uncertain'
                    tally['skip'] += not q.get('searched', not q['reasons'])
                    if mode in ('on', 'both', 'off'):
                        errors = [max(abs(v-u) for v,u in zip(p['box'], goal))
                                  for p in q['places']]
                        d = min(errors, default=999)
                        tally['weak' if amp == 28 else 'strong',
                              'exact' if d == 0 else 'close' if d <= 2 else 'miss'] += 1
                        tally['extra'] += sum(v > 2 for v in errors)
                    elif q['places']:
                        tally[mode] += len(q['places'])
                print(label, crf, module.__name__, round(perf_counter()-start, 3), tally)


if __name__ == '__main__':
    unittest.main()
