"""Thirty fixed observations per synthetic series, one opportunity to flag per method."""
from itertools import product
import json
from math import prod
from pathlib import Path
from random import Random
from statistics import median
import unittest
from mixture07 import mixture_cross, mixture_path
from sequential07 import first_cross
from shadow07 import bounds


def compare(mode,seed,count=5000):
    rng = Random(seed)
    steps = {'four_in_five':[], 'single':[], 'mixture':[]}
    for _ in range(count):
        if mode == 'late':
            ys = [1]*10+[0]*20
        elif mode == 'blocks':
            ys = [y for y in (rng.randrange(2) for _ in range(5)) for _ in range(6)]
        else:
            ys = [int(rng.random()<mode) for _ in range(30)]
        padded = [None]+ys
        old = next((i+4 for i in range(27) if bounds(1,padded[i:i+5])['status']=='conflict'),None)
        for key,n in (('four_in_five',old),('single',first_cross(1,ys)),('mixture',mixture_cross(1,ys))):
            if n is not None:
                steps[key].append(n-(10 if mode=='late' else 0))
    return {k:[len(v),median(v) if v else None] for k,v in steps.items()}


class Mixture(unittest.TestCase):
    def test_all_starts_against_reference(self):
        for ys in product((None,0,1),repeat=5):
            for side in (0,1):
                vals = [1.8 if y is not None and y!=side else .2 for y in ys]
                for i,v in enumerate(mixture_path(side,ys),1):
                    brute = sum(prod(vals[start:i]) for start in range(30))/30
                    self.assertAlmostEqual(v,brute)

    def test_cutoff_and_cost(self):
        self.assertIsNone(mixture_cross(1,[1]*30+[0]*30))
        self.assertIsNone(mixture_cross(1,[None]*30))
        self.assertIsNone(first_cross(1,[1]*10+[0]*20))
        for before in (0,10):
            n=mixture_cross(1,[1]*before+[0]*(30-before))
            self.assertLessEqual(n-before,12)
            self.assertGreater(n-before,6)

    def test_reproduce_paired_streams(self):
        old = json.loads(Path(__file__).with_name(
            'sequential_results07.json').read_text())['735142']
        for mode in (.5,.8,0,.1,.4,'late','blocks'):
            new = compare(mode,735142)
            self.assertEqual(old[str(mode)]['four_in_five'],new['four_in_five'][0])
            self.assertEqual(old[str(mode)]['sequential'],new['single'][0])


if __name__=='__main__':
    print(json.dumps({str(seed):{str(m):compare(m,seed) for m in
        (.5,.8,0,.1,.4,'late','blocks')} for seed in (735142,924005)},indent=2))
