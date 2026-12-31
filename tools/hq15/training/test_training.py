import json
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .learner import UNKNOWN, WAIT, decide, fit, read
    from .practice import HERE, practice
else:
    from learner import UNKNOWN, WAIT, decide, fit, read
    from practice import HERE, practice

CARDS = json.loads((HERE / 'lesson.json').read_text(encoding='utf-8'))
RULE, SIZES = fit(CARDS)
BODY = [[100, 119, 98, 115], [115, 121, 114, 120], [120, 122, 116, 117]]
X = dict(direction=1, lower=90, upper=110, bars=BODY)


def packet(i, bar):
    return dict(stream='SIM/M1', end=i, received=i, final=True, **dict(zip('ohlc', bar)))


class Training(unittest.TestCase):
    def test_requires_unique_support(self):
        self.assertIsNone(fit(CARDS[:2])[0])
        self.assertIsNone(fit(CARDS + [dict(CARDS[-1], expected='CONF')])[0])
        self.assertEqual(SIZES, [20, 10, 10, 1, 1, 1])
        self.assertEqual(read(X, None), UNKNOWN)

    def test_first_observation_only(self):
        for n in (1, 2):
            self.assertEqual(read(dict(X, bars=BODY[:n]), RULE), WAIT)
        self.assertEqual(read(X, RULE), ('CONF', 3, 3))
        for extra in range(1, 6):
            later = [[117+i, 121+i, 115+i, 118+i] for i in range(extra)]
            self.assertEqual(read(dict(X, bars=BODY + later), RULE), ('CONF', 3, 3))

    def test_known_only_after_receipt(self):
        rows = [packet(i+1, b) for i, b in enumerate(BODY + [[117, 125, 116, 123]])]
        rows[1]['received'] = 4
        self.assertEqual(decide(rows, 3, 1, 110, 90, RULE), UNKNOWN)
        self.assertEqual(decide(rows[::-1], 4, 1, 110, 90, RULE), ('CONF', 3, 4))
        self.assertEqual(decide(rows + [rows[0]], 4, 1, 110, 90, RULE), UNKNOWN)
        rows[2]['final'] = False
        self.assertEqual(decide(rows, 4, 1, 110, 90, RULE), UNKNOWN)

    def test_future_never_changes_answer(self):
        rows = [packet(i+1, b) for i, b in enumerate(BODY)]
        self.assertEqual(decide(rows, 2, 1, 110, 90, RULE), WAIT)
        rows[2]['l'] = -50
        self.assertEqual(decide(rows, 2, 1, 110, 90, RULE), WAIT)
        self.assertEqual(decide(rows, 3, 1, 110, 90, RULE), UNKNOWN)

    def test_ambiguous_or_inconsistent(self):
        for last in ([120,122,100,104], [120,122,108,110], [120,122,119,120],
                     [121,123,120,122], [120,119,115,116], [120,125,85,122]):
            self.assertEqual(read(dict(X, bars=BODY[:2] + [last]), RULE), UNKNOWN)
        for change in (dict(direction=True), dict(lower=111), dict(bars=[]), dict(bars=[[105,111,103,110]])):
            self.assertEqual(read(dict(X, **change), RULE), UNKNOWN)

    def test_cues_rejected(self):
        for name in ('answer', 'label', 'filename', 'id', 'total', 'teacher', 'group'):
            self.assertEqual(read(dict(X, **{name:'BOS'}), RULE), UNKNOWN)
        self.assertEqual(read(dict(X, bars=[BODY[0]+['BOS']]), RULE), UNKNOWN)

    def test_side_scale_and_direction(self):
        for sign in (-1, 1):
            for scale in (1, 5):
                def transform(v):
                    return 1000 + scale * sign * (v-100)
                bars = [[transform(o), max(transform(h), transform(l)),
                         min(transform(h), transform(l)), transform(c)] for o,h,l,c in BODY]
                for trend in (-1, 1):
                    x = dict(direction=trend, upper=1000+10*scale, lower=1000-10*scale, bars=bars)
                    self.assertEqual(read(x, RULE), ('CONF' if sign==trend else 'BOS', 3, 3))

    def test_rerun(self):
        with tempfile.TemporaryDirectory() as d:
            result = practice(Path(d))
            self.assertEqual(result['trained']['prefix_exact'], 4064)
            self.assertEqual(result['trained']['final_exact_with_time'], 192)
            self.assertEqual(result['two_body_control']['early_sequences'], 96)
            for name in ('memory.json', 'run.json', 'journal.tsv'):
                self.assertEqual((Path(d)/name).read_bytes(), (HERE/'practice_copy'/name).read_bytes().replace(b'\r\n', b'\n'))


if __name__ == '__main__':
    unittest.main()
