"""Synthetic test and reproducible demo, no advisers or external prices."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import linked
import trial
from test_trial import fx, A, B, C, T, ROLES


def prepare(root, name, at, missing=False, gap=False, lost=False, shifted=False):
    d = at+500
    prices = {A:90, B:100, C:50}
    roster, snap = fx.market(name,at)
    quotes = []
    for i,c in enumerate(snap["candidates"]):
        s = c["symbol"]
        value = None if missing and s==C else prices[s]
        c["inputs"] = dict(price=fx.obs(value,at-600),oi=fx.obs(900-i,at-600))
        quotes.append(dict(fx.obs(prices[s]+int(shifted and s==A),d-300),symbol=s))
    db = trial.j.Journal(":memory:",clock=lambda:at)
    try:
        db.add(roster)
        db.add(snap)
        if gap:
            k=fx.card(name,A,at)
            db.add(k)
            db.add(fx.base(name,"recheck","gap",at,card=k["id"],input="price",
                           verdict="gap",evidence_ref="test"))
        head = db.export(root/(name+".jsonl"))
    finally:
        db.close()
    folder = root/name
    pin = trial.start(folder,root/(name+".jsonl"),head,snap["id"],d,
                      dict.fromkeys(ROLES,"synthetic-1"),quotes,needs=["oi"])

    def answer(data, role):
        out={}
        for item in json.loads(data)["candidates"]:
            s=item["symbol"]
            choose = (s==A) == (name=="one")
            if role=="A":
                choose = s==C
            if role=="B" or not choose:
                out[s]=dict(action="pass",reason="fixture pass")
            else:
                p=item["inputs"]["price"]["value"] if not item["gap"] else 1
                out[s]=dict(action="idea", entry="now",side="long",expires_ms=d+60001,
                            reason="one unit at D",trigger=dict(text="at D",level=p),
                            cancel=dict(text="floor",level=p-20),target=dict(text="cap",level=p+20))
        return out
    for role in ROLES:
        trial.run(folder,pin,role,None if lost and role=="B" else
                  lambda data:answer(data,role))
    return folder,pin


def demo(root, *, final=40, **kw):
    refs = [prepare(root,"one",T,**kw),prepare(root,"two",T+60000,**kw)]
    frozen = linked.freeze(refs)
    receipts=[]
    for i,(folder,pin) in enumerate(refs):
        def outcome():
            end = T+500+(i+1)*60000
            return dict(snapshot=folder.name+":snap", through_ms=end,
                        prices={A:100,B:103,C:final},
                        received_ms={A:end,B:end,C:end if final is not None else None})
        receipts.append(linked.release_next(refs,frozen,receipts,outcome))
    return refs,frozen,receipts


class Integration(TestCase):
    def prepare(self,**kw):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return demo(Path(tmp.name),**kw)

    def test_choices(self):
        args=self.prepare()
        r=linked.evaluate(*args)
        self.assertEqual(r,linked.evaluate(*args))
        self.assertEqual(r["local"]["status"],"order_sensitive")
        scenarios = r["local"]["diagnostic"]["scenarios"]
        self.assertEqual([x["net"] for x in scenarios], [8,-4,9])
        self.assertEqual(scenarios[1]["entered"], [("one:snap", A), ("two:snap", C)])
        self.assertEqual(scenarios[1]["fees"],4)
        self.assertEqual(r["A"]["diagnostic"]["entry_first"]["net"],-12)
        self.assertEqual(r["B"]["status"],"no_entry")
        self.assertTrue(all(len(a["decisions"])==6 for a in r.values()))
        with self.assertRaises(ValueError):
            linked.freeze(args[0])

    def test_gaps(self):
        r=linked.evaluate(*self.prepare(missing=True,gap=True,lost=True))
        self.assertTrue(all(v["status"]=="incomplete" for v in r.values()))
        self.assertEqual(r["local"]["decisions"][0]["status"],"insufficient")
        self.assertEqual(r["B"]["decisions"][1]["status"],"unavailable")
        self.assertIsNone(r["local"]["diagnostic"])
        self.assertIsNone(r["local"]["partial"]["net"])
        self.assertIn(("two:snap", B), [d["key"] for d in r["local"]["decisions"] if d["status"]=="idea"])

    def test_no_inferred_fill(self):
        r=linked.evaluate(*self.prepare(shifted=True))
        self.assertIn("excluded",r["local"]["decisions"][0])
        self.assertEqual(r["local"]["status"],"incomplete")

    def test_external_pins(self):
        refs,pin,receipts=self.prepare()
        for args in [(refs,"bad",receipts),(refs,pin,receipts[::-1]),(refs[:1],pin,receipts[:1])]:
            with self.assertRaises(ValueError):
                linked.evaluate(*args)

    def test_missing_exit(self):
        r=linked.evaluate(*self.prepare(final=None))
        self.assertEqual(r["A"]["status"],"incomplete")
        self.assertEqual(r["local"]["status"],"incomplete")


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        print(json.dumps(linked.evaluate(*demo(Path(tmp))),ensure_ascii=False,indent=2))
