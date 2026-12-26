from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import itertools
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

    def take(self, sources, callbacks, snap=None):
        return panel.take(self.path,snap or snapshot(),"XYZ",self.versions,sources,callbacks)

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
