"""Explicit permutations as a small independent oracle. No market data."""
from itertools import permutations, product
from random import Random
import unittest
from capital import Batch, Exit, compare

T = 1798200000000
M = 60000


def batch(key, at, values, **kw):
    def obs(v):
        return dict(source="fixture", value=v, event_ms=at-800,
                    available_ms=at-700, verified_ms=at-600)
    items = [dict(symbol=s, inputs=dict(price=obs(price), oi=obs(900-i)))
             for i, (s, price) in enumerate(values)]
    return Batch(dict(id=key, mode="fixture", kind="snapshot", at_ms=at-500,
                      candidates=items), at, 2000, 15000, 1, **kw)


def reference(start, prices, exits, groups):
    """Inputs here have no ordering uncertainty except the entry/exit merge."""
    def orders(buys, sells):
        for p in permutations(buys+sells):
            if [x for x in p if x in buys] == buys:
                yield p
    outcomes = set()
    for path in product(*(orders(*group) for group in groups)):
        cash, entered = start, []
        for block in path:
            for op, key in block:
                if op == "+" and cash >= prices[key]+1:
                    cash -= prices[key]+1
                    entered.append(key)
                elif op == "-" and key in entered:
                    cash += exits[key]-1
        outcomes.add((tuple(entered),cash-start))
    return outcomes


def grid(count=600):
    rng = Random(169)
    missing = spurious = outside = false_same = 0
    for _ in range(count):
        start = rng.randint(5,50)
        buys = [[(str(i),str(j)) for j in range(rng.randint(1,m+1))]
                for i,m in enumerate((1,2))]
        prices = {k:rng.randint(1,25) for group in buys for k in group}
        exits = {k:rng.randint(1,30) for k in prices}
        groups = [([("+",k) for k in group], [("-",k) for k in buys[i-1]] if i else [])
                  for i,group in enumerate(buys+[[]])]
        truth = reference(start,prices,exits,groups)
        batches = [batch(str(i),T+i*M,[(k[1],prices[k]) for k in group])
                   for i,group in enumerate(buys)]
        sales = [Exit(k,T+(int(k[0])+1)*M,x,1) for k,x in exits.items()]
        result = compare(start,batches,sales)
        runs = result.get("runs", [result["entry_first"],result["exit_first"]])
        actual = {(tuple(r["key"] for r in a["ledger"] if r["action"]=="enter"),a["net"])
                  for a in runs}
        low, high = min(x[1] for x in actual),max(x[1] for x in actual)
        missing += bool(truth-actual)
        spurious += bool(actual-truth)
        outside += any(not low<=net<=high for _,net in truth)
        false_same += len(truth)>1 and result["status"]=="same_in_all_runs"
    return missing,spurious,outside,false_same


class Order(unittest.TestCase):
    def test_grid(self):
        self.assertEqual(grid(),(0,0,0,0))

    def test_middle(self):
        r=compare(101,[batch("a",T,[("A",90)]),batch("bc",T+M,[("B",100),("C",50)])],
                  [Exit(("a","A"),T+M,100,1),Exit(("bc","B"),T+2*M,103,1),
                   Exit(("bc","C"),T+2*M,40,1)])
        self.assertEqual([s["net"] for s in r["scenarios"]],[8,-4,9])

    def test_mixed_precision_and_own_bucket_exit(self):
        b = batch("s",T,[("A",10)],resolution_ms=M)
        for x in (Exit(("s","A"),T+M,9,1), Exit(("s","A"),T,9,1,M),
                  Exit(("s","A"),T+1,9,1,M)):
            with self.assertRaises(ValueError):
                compare(101,[b],[x])
        self.assertEqual(compare(101,[b],[Exit(("s","A"),T+M,9,1,M)])["runs"][0]["net"],-3)

    def test_sequence(self):
        from dataclasses import replace
        a = batch("z",T,[("A",100)])
        b = batch("a",T,[("B",100)])
        with self.assertRaisesRegex(ValueError,"sequence"):
            compare(101,[a,b],[])
        r = compare(101,[replace(b,sequence=2),replace(a,sequence=1)],[])
        self.assertEqual(r["runs"][0]["open_keys"],[("z","A")])

    def test_reject_excess_not_truncate(self):
        rows=[(str(i),1) for i in range(8)]
        a=batch("a",T,rows)
        b=batch("b",T+M,rows)
        with self.assertRaisesRegex(ValueError,"Too many paths"):
            compare(101,[a,b],[Exit(("a",s),T+M,1,1) for s,_ in rows])

    def test_two_separate_releases(self):
        rows=[("A",10),("B",10)]
        a=batch("a",T,rows)
        b=batch("b",T+M,[("C",10),("D",8)])
        x=[Exit(("a",s),T+M,p,1) for s,p in [("A",8),("B",11)]]
        x.extend(Exit(("b",s),T+2*M,11,1) for s in ("C","D"))
        r=compare(22,[a,b],x)
        self.assertEqual(len(r["runs"]),9)
        self.assertEqual({a["net"] for a in r["runs"]},{-5,-6,-4})
