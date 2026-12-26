"""Synthetic M1 seam. Run with python3 -m unittest test_panel test_capital."""
from dataclasses import replace
from itertools import product
import json
import unittest

from capital import Batch, Exit, compare, replay

T = 1798200000000
U = T + 60000
V = U + 60000


def batch(name, at):
    def observation(value):
        return dict(source="synthetic", value=value, event_ms=at-800,
                    available_ms=at-700, verified_ms=at-600)
    candidates = [dict(symbol=s, reason="fixture", inputs=dict(
        price=observation(10000), oi=observation(score)))
        for s, score in (("TEST-B", 600), ("TEST-A", 700))]
    snap = dict(kind="snapshot", id=name, session="s", mode="fixture",
                source="synthetic", roster="s:roster", at_ms=at-500,
                candidates=candidates, rejected={})
    return Batch(snap, at, 2000, 15000, 10)


def example():
    return [batch("first", T), batch("next", U)], [
        Exit(("first","TEST-A"), U, 10020, 10),
        Exit(("first","TEST-B"), U, 11000, 10),
        Exit(("next","TEST-A"), V, 9950, 10),
        Exit(("next","TEST-B"), V, 10100, 10)]


class CashTest(unittest.TestCase):
    def setUp(self):
        self.b, self.x = example()

    def run_pair(self, start=10010):
        return compare(start, self.b, self.x)

    def test_order(self):
        r = self.run_pair()
        self.assertEqual(r["status"], "order_sensitive")
        a,b = r["entry_first"], r["exit_first"]
        self.assertEqual((a["cash"], a["fees"], a["net"]), (10010,20,0))
        self.assertEqual((b["cash"], b["fees"], b["net"]), (9940,40,-70))
        for run, expected in ((a,["enter","skip","skip","skip","exit"]),
                              (b,["enter","skip","exit","enter","skip","exit"])):
            self.assertEqual([x["action"] for x in run["ledger"]],expected)
            self.assertEqual(run["ledger"][0]["key"],("first","TEST-A"))
            self.assertEqual(sum(x["fee"] for x in run["ledger"]),run["fees"])
            self.assertEqual(sum(x["net"] or 0 for x in run["ledger"]),run["net"])

    def test_entry_cost_is_reserved(self):
        r = self.run_pair(10009)["exit_first"]
        self.assertTrue(all(x["reason"]=="capital" for x in r["ledger"]))
        self.assertEqual((r["cash"],r["fees"]),(10009,0))

    def test_fee_shortfall(self):
        self.x[0]=replace(self.x[0],fee=11)
        r=self.run_pair()
        self.assertEqual(r["status"],"same_in_all_runs")
        self.assertEqual(r["exit_first"]["net"],-1)

    def test_true_sequence(self):
        for dt, net in [(-1,-70),(1,0)]:
            self.x[0]=replace(self.x[0],available_ms=U+dt)
            r=self.run_pair()
            self.assertEqual(r["status"],"same_in_all_runs")
            self.assertEqual(r["entry_first"]["net"],net)

    def test_same_pnl_different_attempts(self):
        self.x[2]=replace(self.x[2],price=10020)
        self.assertEqual(self.run_pair()["status"],"order_sensitive")

    def test_no_exit(self):
        del self.x[0]
        r=self.run_pair()
        self.assertEqual(r["status"],"incomplete")
        self.assertEqual(r["exit_first"]["open_keys"],[("first","TEST-A")])
        self.assertEqual(r["exit_first"]["cash"],0)
        self.assertIsNone(r["exit_first"]["net"])

    def test_reordering(self):
        for c in self.b:
            c.snapshot["candidates"][0]["inputs"]["oi"]["value"]=700
        baseline=self.run_pair()
        for c in self.b:
            c.snapshot["candidates"].reverse()
        self.b.reverse()
        self.x.reverse()
        self.assertEqual(self.run_pair(),baseline)

    def test_future_substitution(self):
        prefix=self.run_pair()["entry_first"]["ledger"][:4]
        self.x=[replace(x,price=20000) for x in self.x]
        self.assertEqual(self.run_pair()["entry_first"]["ledger"][:4],prefix)

    def test_age_on_decision(self):
        fields=self.b[0].snapshot["candidates"][1]["inputs"]
        for name, limit in (("price",2000),("oi",15000)):
            fields[name]["event_ms"]=T-limit
            self.assertEqual(self.run_pair()["exit_first"]["ledger"][0]["key"][1],"TEST-A")
            fields[name]["event_ms"]-=1
            r=self.run_pair()
            self.assertEqual(r["status"],"incomplete")
            self.assertEqual(r["exit_first"]["ledger"][1]["reason"],name+"_stale")
            fields[name]["event_ms"]=T-800

    def test_unavailable(self):
        fields=self.b[0].snapshot["candidates"][1]["inputs"]
        for key, value in (("verified_ms",T-499),("verified_ms",None),("value",None)):
            saved=fields["price"][key]
            fields["price"][key]=value
            r=self.run_pair()["entry_first"]
            self.assertEqual(r["ledger"][1]["reason"],"price_unavailable")
            self.assertIsNone(r["net"])
            fields["price"][key]=saved

    def test_revocation(self):
        self.b[0]=replace(self.b[0],revoked=frozenset(["TEST-A"]))
        self.assertEqual(self.run_pair()["entry_first"]["ledger"][1]["reason"],"revoked")

    def test_invalid_events(self):
        x=self.x[0]
        for bad in [self.x+[x], [replace(x,key=("absent","TEST-A"))],
                    [replace(x,available_ms=T)], [replace(x,fee=-1)],
                    [replace(x,price=True)]]:
            with self.assertRaises(ValueError):
                compare(10010,self.b,bad)
        with self.assertRaises(ValueError):
            compare(10010,self.b*2,self.x)
        self.b[0].snapshot["mode"]="market"
        with self.assertRaises(ValueError):
            self.run_pair()

    def test_split_snapshot_rejected(self):
        self.b[1].snapshot["id"] = "first"
        self.b[0].snapshot["candidates"].pop()
        self.b[1].snapshot["candidates"].pop(0)
        with self.assertRaisesRegex(ValueError, "Repeated snapshot"):
            compare(10010, self.b, [])

    def test_control_skip_exit_cannot_credit(self):
        baseline = self.run_pair()
        # First B always skips. Next B can enter after a partial release.
        self.x = [x for x in self.x if x.key != ("first","TEST-B")]
        self.assertEqual(self.run_pair(), baseline)

    def test_conservation_grid(self):
        for cash, price, dt, first in product(
                [0,10000,10009,10010,20019,20020,30030],
                [10,9900,10019,10020,11000],[-1,0,1],[False,True]):
            exits=[replace(x,price=price,available_ms=x.available_ms+dt) for x in self.x]
            r=replay(cash,self.b,exits,release_first=first)
            fills=sum(x["action"]=="enter" for x in r["ledger"])
            self.assertEqual(r["cash"],cash+fills*(price-10020))
            self.assertEqual(r["fees"],fills*20)
            self.assertEqual(len(r["ledger"]),4+fills)


class MixedOrder(unittest.TestCase):
    def test_mixed_orders_reverse_sign(self):
        # Two independent pairs of batches. First reinvestment gains 80.
        # A new holding after the first pair returns its cost at the next tie.
        b, x = example()
        x[2] = replace(x[2], price=10100)
        b.extend([batch("third", V+60000), batch("fourth", V+120000)])
        x.extend([Exit(("third","TEST-A"), V+120000, 10020, 10),
                  Exit(("fourth","TEST-A"), V+180000, 9950, 10)])
        r = compare(10010, b, x)
        self.assertEqual([r[k]["net"] for k in ("entry_first","exit_first")], [0,10])
        self.assertEqual(r["tie_ms"], [U, V+120000])
        # The old fixture lacked a sale for fourth B, now reachable.
        self.assertEqual(r["status"], "incomplete")
        self.assertIn(None, [v["net"] for v in r["scenarios"]])
        x.append(Exit(("fourth","TEST-B"), V+180000, 10020, 10))
        r = compare(10010,b,x)
        self.assertEqual(len(r["runs"]),9)
        self.assertEqual({v["net"] for v in r["scenarios"]}, {0,-70,80,10})
        self.assertEqual(r["status"], "order_sensitive")

    def test_too_many_ties(self):
        b = [batch(str(i), T+i*60000) for i in range(10)]
        x = [Exit((str(i),"TEST-A"),T+(i+1)*60000,10020,10) for i in range(9)]
        with self.assertRaisesRegex(ValueError, "More than 8"):
            compare(10010, b, x)


if __name__ == "__main__":
    print(json.dumps(compare(10010,*example()),indent=2))
