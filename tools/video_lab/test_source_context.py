"""Synthetic checks. Run as a script for codec-dependent measurements."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_source_motion import compress, ct, frames, hits, np, scan


def remaining(nav):
    return dict(isolated=[
        dict(frame=e['frame'], segments=[e['segments'][i] for i in row['other']])
        for e, row in zip(nav['isolated'], nav['motion_context']['rows'], strict=True)])


def shift(step, at, width=320):
    data = np.full((40, 270, 320), 128, 'u1')
    data[:, :180] = (np.linspace(60, 85, 180, dtype=int)[:, None]
                     + np.linspace(0, 30, 320, dtype=int))
    for i, y in enumerate(data):
        y[100 + step * (i >= at), :width] += 20
    return data


def drag():
    data = frames('full', False)
    for i in range(30, 38):
        data[i, 100+i, 110:210] = 116
    return data


@unittest.skipIf(np is None, 'needs NumPy')
class Context(unittest.TestCase):
    def test_crosshair_and_level(self):
        for kind in ('full', 'panel', 'dash', 'pause', 'step'):
            nav = scan(frames(kind))['navigation']
            self.assertEqual(hits(remaining(nav)), (10, 0))
        # The two isolated endpoints of a dragged level can resemble a cursor.
        nav = scan(drag())['navigation']
        self.assertEqual([e['frame'] for e in nav['isolated']], [30, 38])
        self.assertEqual(nav['motion_context']['nearby_transitions'], 2)
        self.assertEqual([e['segments'][0]['position'] for e in nav['isolated']], [130, 137])
        self.assertEqual(len(nav['possible_motion']), 7)

    def test_cut_mixed_and_support(self):
        def row(p):
            return dict(axis='row', position=p, start=0, end=80)
        other = dict(row(10), axis='column')
        nav = dict(isolated=[dict(frame=1, original_s=.04, segments=[row(20), row(50)])],
                   possible_motion=[dict(frame=i, segments=[row(18+i), other])
                                    for i in (3, 4)], long_lines=[])
        result = ct.motion_context(nav, [])
        self.assertEqual(result['rows'][0]['nearby'], [dict(index=0, frames=[3, 4])])
        self.assertEqual(result['rows'][0]['other'], [1])
        self.assertEqual(ct.motion_context(nav, [dict(frame=2)])['nearby_transitions'], 0)
        nav['possible_motion'][0]['segments'] = [row(21), row(22)]
        self.assertEqual(ct.motion_context(nav, [])['nearby_transitions'], 0)

    def test_fallback(self):
        good = scan(drag())
        with patch.object(ct, 'motion_context', side_effect=MemoryError):
            bad = scan(drag())
        self.assertEqual(bad['navigation'].pop('motion_context')['state'], 'unavailable')
        good['navigation'].pop('motion_context')
        self.assertEqual(good, bad)

    def test_spread(self):
        data = shift(20, 15)
        for i, delta in enumerate((5, 10, 15), 12):
            data[i, 100] -= delta
            data[i, 120] += delta
        report = scan(data)
        self.assertFalse(report['edges'])
        self.assertTrue(report['differences'])


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        for kind in ('full', 'panel', 'dash', 'step', 'pause'):
            for marked in (0, 1):
                raw = compress(Path(folder)/f'{kind}{marked}.mp4', frames(kind, marked), 28)
                nav = scan(raw)['navigation']
                context = nav['motion_context']
                for event, row in zip(nav['isolated'], context['rows'], strict=True):
                    idx = row['other'] + [s['index'] for s in row['nearby']]
                    assert row['frame'] == event['frame']
                    assert sorted(idx) == list(range(len(event['segments'])))
                print(kind, marked, context['total'], context['other_transitions'],
                      hits(nav), hits(remaining(nav)))
        for step in (4, 20):
            for at in range(13, 19):
                raw = compress(Path(folder)/f'{step}-{at}.mp4', shift(step, at), 28)
                report = scan(raw)
                print(step, at, [e['frame'] for e in report['edges']],
                      [(d['first'], d['last']) for d in report['differences']])
