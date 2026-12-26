from pathlib import Path
from sys import float_info
from tempfile import TemporaryDirectory
from unittest import TestCase
import itertools
import json
import panel


def observation(value, t=990):
    return dict(source="fixture", event_ms=900,available_ms=t,verified_ms=t,value=value)


def snapshot():
    return dict(kind="snapshot",at_ms=1000,id="sample",candidates=[
        dict(symbol="XYZ",reason="hidden note",inputs={"price":observation(104),
            "oi":observation(500,1001),"future":observation(999)})])


class Protocol(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/"trial"
        self.versions = dict(local="local-test",A="stub-a",B="stub-b")

    def take(self, sources, callbacks, snap=None, **kwargs):
        return panel.take(self.path,snap or snapshot(),"XYZ",self.versions,sources,callbacks,**kwargs)

    def test_four_masks(self):
        for a,b in itertools.product([False,True],repeat=2):
            self.path = Path(self.tmp.name)/f"{a}-{b}"
            seen = []
            def call(role):
                def evaluate(x):
                    if role != "local":
                        self.assertTrue((self.path/"local.json").exists())
                    seen.append((role,x))
                    return dict(local=1,A=2,B=3)[role]
                return evaluate
            enabled = {k for k,v in [("A",a),("B",b)] if v}
            result = self.take(enabled,{k:call(k) for k in self.versions})
            self.assertEqual([k for k,_ in seen],["local"]+sorted(enabled))
            self.assertEqual(len({x for _,x in seen}),1)
            self.assertEqual(result,panel.restore(self.path))
            self.assertEqual(set(result[0]), enabled|{"local"})
            if a and b:
                self.assertEqual(result[1]["local+A+B"],2)
                self.assertEqual(result[1]["A+B"],2.5)

    def test_unknown_is_not_a_vote(self):
        def timeout(_):
            raise TimeoutError
        answers,mix = self.take({"A","B"},dict(local=lambda _:0,A=timeout))
        self.assertEqual(answers["A"]["status"],"timeout")
        self.assertEqual(answers["B"]["status"],"unavailable")
        self.assertTrue(all(x is None for x in mix.values()))

    def test_rejected_price(self):
        snap = snapshot()
        snap["candidates"][0]["inputs"]["price"]["verified_ms"]=None
        results,_ = self.take({"A"},dict(local=lambda _:self.fail(),A=lambda _:self.fail()),snap)
        self.assertEqual(results["local"]["status"],"insufficient")

    def test_no_hint_or_lookahead(self):
        snap = snapshot()
        x = panel.packet(snap,"XYZ",("price","oi"))
        self.assertNotIn(b"hidden note",x)
        self.assertNotIn(b"future",x)
        self.assertNotIn(b"500",x)
        snap["candidates"][0]["inputs"]["oi"]["value"] = -555
        self.assertEqual(x,panel.packet(snap,"XYZ",("price","oi")))

    def test_age_from_event_at_snapshot_or_decision(self):
        snap = snapshot()
        snap["candidates"][0]["inputs"]["oi"] = observation(500)
        def inputs(**kwargs):
            return json.loads(panel.packet(snap, "XYZ", ("price", "oi"), **kwargs))["inputs"]
        limits = {"price":100, "oi":101}
        self.assertEqual(inputs(limits=limits), inputs())
        later = inputs(limits=limits, decision_ms=1001)
        self.assertIsNone(later["price"])
        self.assertEqual(later["oi"]["value"], 500)
        self.assertIsNone(inputs(limits={"price":100,"oi":99})["oi"])
        self.assertEqual(inputs(decision_ms=1001), inputs())

    def test_later_decision_does_not_extend_visibility(self):
        snap = snapshot()
        for times in ((1001,1001,1001), (900,1001,1001), (900,990,1001), (900,990,989)):
            with self.subTest(times=times):
                price = snap["candidates"][0]["inputs"]["price"]
                price["event_ms"], price["available_ms"], price["verified_ms"] = times
                raw = panel.packet(snap, "XYZ", ("price",), limits={"price":500}, decision_ms=1200)
                self.assertIsNone(json.loads(raw)["inputs"]["price"])

    def test_stale_price_blocks_all_and_records_policy(self):
        called = []
        limits = {"price":100, "oi":200}
        results = self.take({"A","B"}, {k:called.append for k in self.versions},
                            limits=limits, decision_ms=1001)
        self.assertEqual(called, [])
        self.assertEqual(results, panel.restore(self.path))
        plan = json.loads((self.path/"plan.json").read_bytes())
        self.assertEqual(plan["limits"], limits)
        self.assertEqual(plan["decision_ms"], 1001)
        for answer in results[0].values():
            self.assertEqual(answer["status"], "insufficient")
            self.assertEqual(answer["limits"], limits)
            self.assertEqual(answer["decision_ms"], 1001)

    def test_optional_timing_parameters(self):
        for i, options in enumerate(({}, {"decision_ms":1000}, {"limits":{"price":100}})):
            with self.subTest(options=options):
                self.path = Path(self.tmp.name)/str(i)
                results = self.take(set(), {"local":lambda _:1}, fields=("price",), **options)
                self.assertEqual(results, panel.restore(self.path))
                answer = results[0]["local"]
                self.assertEqual(answer["status"], "ok")
                self.assertEqual({k:answer[k] for k in ("limits","decision_ms") if k in answer}, options)

    def test_invalid_timing_rejected_before_writing(self):
        invalid = [{"decision_ms":v} for v in (999, True, 1000.0, "1000", 2**63)]
        invalid += [{"limits":v} for v in ([], {}, {"price":1}, {"price":1,"oi":2,"other":3})]
        invalid += [{"limits":{"price":1,"oi":v}} for v in (0, -1, True, 1.5, "1", 10**400)]
        for options in invalid:
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.take(set(), {}, **options)
        self.assertFalse(self.path.exists())

    def test_restore_rechecks_policy_against_input(self):
        self.take(set(), {"local":lambda _:1}, fields=("price",), limits={"price":100})
        receipt = json.loads((self.path/"receipt.json").read_bytes())
        for limit, message in ((True,"Bad age limits"), (99,"Invalid or stale input")):
            with self.subTest(limit=limit):
                receipt["plan"]["limits"]["price"] = limit
                (self.path/"receipt.json").write_bytes(panel.as_bytes(receipt))
                (self.path/"plan.json").write_bytes(panel.as_bytes(receipt["plan"]))
                with self.assertRaisesRegex(ValueError, message):
                    panel.restore(self.path)

    def test_duplicate(self):
        self.take(set(),{})
        with self.assertRaises(FileExistsError):
            self.take(set(),dict(local=lambda _:self.fail()))

    def test_incomplete_or_changed(self):
        self.take({"A"},{})
        (self.path/"A.json").unlink()
        with self.assertRaises(FileNotFoundError):
            panel.restore(self.path)
        (self.path/"input.json").write_text("{}")
        with self.assertRaises(ValueError):
            panel.restore(self.path)

    def test_invalid_not_counted(self):
        answers,mix = self.take({"A"},dict(local=lambda _:None,A=lambda _:float("nan")))
        self.assertEqual(answers["local"]["status"],"abstain")
        self.assertEqual(answers["A"]["status"],"invalid")
        self.assertIsNone(mix["local+A"])

    def test_oversized_integer_does_not_interrupt_trial(self):
        results = self.take({"A","B"}, dict(local=lambda _:1, A=lambda _:10**400, B=lambda _:3))
        answers, mixes = results
        self.assertEqual(answers["A"]["status"], "invalid")
        self.assertIsNone(answers["A"]["value"])
        self.assertEqual(mixes["local+B"], 2)
        self.assertIsNone(mixes["local+A+B"])
        self.assertEqual(results, panel.restore(self.path))
        snap = snapshot()
        snap["candidates"][0]["inputs"]["price"]["value"] = 10**400
        raw = panel.packet(snap, "XYZ", ("price",))
        self.assertIsNone(json.loads(raw)["inputs"]["price"])

    def test_means_round_only_after_aggregation(self):
        largest = float_info.max
        for i, value in enumerate((largest, -largest, 5e-324)):
            with self.subTest(value=value):
                self.path = Path(self.tmp.name)/str(i)
                _, mixes = self.take({"A","B"}, {k:lambda _:value for k in self.versions})
                self.assertEqual(set(mixes.values()), {value})
        self.path = Path(self.tmp.name)/"cancellation"
        _, mixes = self.take({"A","B"}, dict(local=lambda _:largest, A=lambda _:1, B=lambda _:-largest))
        self.assertEqual(mixes["local+A+B"], 1/3)

    def test_answer_integrity(self):
        self.take({"A"},{"A":lambda _:2})
        path = self.path/"A.json"
        r = panel.json.loads(path.read_bytes())
        r["value"] = 20
        path.write_bytes(panel.as_bytes(r))
        with self.assertRaisesRegex(ValueError, "Answer changed"):
            panel.restore(self.path)

    def test_sibling_failure(self):
        def fail(_):
            raise RuntimeError()
        answers, mix = self.take({"A","B"},dict(local=lambda _:1,A=fail,B=lambda _:3))
        self.assertEqual(answers["A"]["status"],"error")
        self.assertEqual(mix["local+B"],2)
        self.assertIsNone(mix["local+A+B"])

    def test_receipt(self):
        self.take(set(),{})
        with self.assertRaisesRegex(ValueError, "Receipt changed"):
            panel.restore(self.path,"wrong")
