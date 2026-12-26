"""Synthetic cash availability, validation and recovery checks for ACK 179."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import linked
import trial
import test_intent as fixture
from test_trial import A, B, C, T, D


def outcome(ref, horizon, prices, received):
    return dict(snapshot=ref[0].name+":snap", through_ms=D+horizon,
                prices=prices, received_ms={s:None if t is None else D+t
                                            for s,t in received.items()})


class ExitClock(TestCase):
    def start(self, first=("now",), price=90, second=50, quote=None):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        driver = fixture.Intent()
        driver.root = Path(tmp.name)
        refs = [driver.prepare(first, T, price),
                driver.prepare(["now"], T+90000, second, confirmation=quote)]
        return refs, linked.freeze(refs)

    def finish(self, group, sales, arrivals, last=60):
        refs, frozen = group
        receipts = []
        for data in (outcome(refs[0],60000,sales,arrivals),
                     outcome(refs[1],150000,{A:last},{A:150100})):
            receipts.append(linked.release_next(refs, frozen, receipts, lambda: data))
        first = linked.evaluate(refs, frozen, receipts)
        self.assertEqual(first, linked.evaluate(refs, frozen, receipts))
        self.assertEqual(first["local"]["diagnostic"], first["A"]["diagnostic"])
        return first["local"]

    def test_boundary_and_sign(self):
        for when, last, net, fees in ((60000,60,16,4), (89999,45,1,4),
                                     (90001,60,8,2), (95000,45,8,2)):
            with self.subTest(when=when):
                acc = self.finish(self.start(), {A:100}, {A:when}, last)
                run = acc["diagnostic"]["entry_first"]
                self.assertEqual((run["net"],run["fees"]), (net,fees))
                row = next(r for r in run["ledger"] if r["at_ms"] == D+90000)
                self.assertEqual((row["action"],row["before"]),
                                 ("skip",10) if when > 90000 else ("enter",109))
                self.assertIn((D+when,"exit"), [(r["at_ms"],r["action"]) for r in run["ledger"]])

    def test_tie_is_not_a_forced_sale_first(self):
        state = self.finish(self.start(), {A:100}, {A:90000})
        self.assertEqual(state["status"], "order_sensitive")
        self.assertEqual({x["net"] for x in state["diagnostic"]["runs"]}, {8,16})

    def test_per_symbol(self):
        # Both first buys cost 41. Only the larger release can finance the next one.
        for a,b,cash,action in ((60200,95000,63,"skip"),(95000,60200,78,"enter")):
            group = self.start(("now","now"),40,70)
            result = self.finish(group, {A:45,B:60}, {A:a,B:b}, 80)
            rows = result["diagnostic"]["entry_first"]["ledger"]
            row = next(r for r in rows if r["at_ms"] == D+90000)
            self.assertEqual((row["before"],row["action"]), (cash, action))
            self.assertEqual({r["key"][1]:r["at_ms"]-D for r in rows
                              if r["action"]=="exit" and r["key"][0]==str(T)+":snap"}, {A:a,B:b})

    def test_unknown_and_prefix(self):
        for when, nets in ((60200,[8,16]),(95000,[8])):
            acc = self.finish(self.start(("unknown",)), {A:100}, {A:when})
            self.assertEqual(acc["partial"]["nets"],nets)
            self.assertEqual(acc["status"],"incomplete")
        for when, actions in ((89999,["enter","exit"]), (90000,["enter"]), (95000,["enter"])):
            acc = self.finish(self.start(quote=52), {A:100}, {A:when})
            self.assertFalse(acc["partial"]["bounded"])
            self.assertEqual([r["action"] for r in acc["partial"]["sure"]],actions)

    def test_inconsistent_receipts_never_published(self):
        edits = [lambda f: f.pop("received_ms"), lambda f: f.update(through_ms=D+59999),
                 lambda f: f.update(received_ms={}), lambda f: f.update(received_ms=[]),
                 lambda f: f["received_ms"].update({C:D+60000}),
                 lambda f: f["prices"].update({A:None})]
        edits += [lambda f,t=t: f["received_ms"].update({A:t})
                  for t in (None,True,D+59999,float(D+60000),str(D+60000),2**63)]
        for edit in edits:
            refs,frozen = self.start()
            data = outcome(refs[0],60000,{A:100},{A:60000})
            edit(data)
            with self.assertRaises(ValueError):
                linked.release_next(refs, frozen, [], lambda: data)
            self.assertFalse((refs[0][0]/"outcome.json").exists())
            reader = Mock()
            with self.assertRaises(ValueError):
                linked.release_next(refs, frozen, [], reader)
            reader.assert_not_called()
        missing = self.finish(self.start(),{A:None},{A:None})
        self.assertEqual(missing["partial"]["reason"], "missing_exit")

    def test_receipt_time_alone_cannot_be_revised(self):
        refs, frozen = self.start()
        receipt = linked.release_next(refs, frozen, [],
            lambda: outcome(refs[0],60000,{A:100},{A:95000}))
        path = refs[0][0]/"outcome.json"
        obj = json.loads(path.read_bytes())
        obj["future"]["received_ms"][A] = D+60000
        obj["sha256"] = trial.digest(trial.as_bytes(obj["future"]))
        path.write_bytes(trial.as_bytes(obj))
        reader = Mock()
        with self.assertRaisesRegex(ValueError, "External outcome"):
            linked.release_next(refs, frozen, [receipt], reader)
        reader.assert_not_called()
