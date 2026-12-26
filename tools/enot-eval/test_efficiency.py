"""Synthetic diagnostics. No market archive used."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import subprocess
import sys

import efficiency as ef
import linked
import test_intent as cases
import test_linked
from test_cohort import price
from test_trial import T, A, B, C


def experience(root, actions, exits, ids, *, delay=90000, price=90):
    fixture = cases.Intent()
    fixture.root = root
    refs = [fixture.prepare([act], T+i*delay, price) for i,act in enumerate(actions)]
    groups = [(p.name+":snap", A, idea) for (p,_),idea in zip(refs,ids,strict=True)]
    frozen,pin = ef.freeze(refs,groups)
    receipts = []
    for i, value in enumerate(exits):
        end = T+i*delay+500+60000
        snap = groups[i][0]
        def future():
            return dict(snapshot=snap, through_ms=end, prices={A:value},
                        received_ms={A:end if value is not None else None})
        receipts.append(linked.release_next(refs, frozen, receipts, future))
    return refs,frozen,pin,receipts


def example(root):
    refs = [test_linked.prepare(root,"one",T),test_linked.prepare(root,"two",T+60000)]
    groups = [(p.name+":snap",s,p.name+s) for p,_ in refs for s in (A,B,C)]
    frozen,pin = ef.freeze(refs,groups)
    receipts=[]
    for i in range(2):
        receipts.append(linked.release_next(refs,frozen,receipts,lambda:price(i)))
    return refs,frozen,pin,receipts


class Efficiency(TestCase):
    def folder(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name)

    def probe(self, actions, exits, ids):
        return ef.report(*experience(self.folder(),actions,exits,ids))["local"]

    def test_total_growth_can_hide_lower_trade_efficiency(self):
        rows = ef.report(*example(self.folder()))
        a = rows["local"]
        self.assertEqual(a["status"],"order_sensitive")
        self.assertEqual([(p["net"],p["fees"],p["trades"],p["net_per_trade"],
                           p["net_per_idea"],len(p["capital_skips"])) for p in a["paths"]],
                         [(8,2,1,"8","8",2), (-4,4,2,"-2","-2",1), (9,4,2,"9/2","9/2",1)])
        self.assertEqual(rows["B"]["paths"][0]["trades"],0)

    def test_retry_and_distinct_ideas(self):
        rows = [self.probe(["now","now"],[100,93],g)["paths"][0]
                for g in (["alpha","alpha"],["alpha","beta"])]
        for r in rows:
            self.assertEqual((r["net"],r["trades"],r["net_per_trade"]),(9,2,"9/2"))
        self.assertEqual(rows[0]["by_idea"],{"alpha":9})
        self.assertEqual(rows[1]["by_idea"],{"alpha":8,"beta":1})
        self.assertEqual([r["net_per_idea"] for r in rows],["9","9/2"])

    def test_losing_retry(self):
        p=self.probe(["now","now"],[100,80],["a","a"])["paths"][0]
        self.assertEqual([r["net"] for r in p["closed"]],[8,-12])
        self.assertEqual((p["net_per_trade"],p["net_per_idea"]),("-2","-4"))

    def test_overlapping_add_is_not_a_retry(self):
        args=experience(self.folder(),["now","now"],[55,56],["a","a"],delay=10000,price=40)
        m = ef.report(*args)["local"]["paths"][0]
        self.assertEqual((m["idea_status"],m["ideas"],m["by_idea"],m["net_per_idea"]),
                         ("overlap",None,None,None))
        self.assertEqual((m["trades"], m["fees"], m["net"], m["net_per_trade"]),(2,4,27,"27/2"))

    def test_known_zero_still_counts_as_trade(self):
        p=self.probe(["now","pass"],[92,98],["a","b"])["paths"][0]
        self.assertEqual((p["trades"],p["ideas"],p["net_per_trade"],p["net_per_idea"]),
                         (1,1,"0","0"))

    def test_no_entry(self):
        p=self.probe(["wait","pass"],[95,100],["a","b"])["paths"][0]
        self.assertEqual((p["net"],p["net_per_candidate"],p["net_per_trade"],p["net_per_idea"]),
                         (0,"0",None,None))

    def test_missing_does_not_create_a_zero(self):
        for action,value in [("unknown",95),("legacy",95),("now",None)]:
            p=self.probe([action],[value],["x"])
            self.assertEqual((p["status"],p["paths"]),("incomplete",None))

    def test_incomplete_or_bad_assignment(self):
        refs = [test_linked.prepare(self.folder(),"one",T)]
        rows = [("one:snap",s,s) for s in (A,B,C)]
        for bad in [rows[:2], rows+rows[:1], rows[:2]+[("one:snap",C,A)],
                    rows[:2]+[("one:snap",C," ")]]:
            with self.assertRaises(ValueError):
                ef.freeze(refs,bad)
        ef.freeze(refs,rows)
        with self.assertRaises(ValueError):
            ef.freeze(refs,rows[:2]+[("one:snap",C,"new")])

    def test_posthoc_change(self):
        args=example(self.folder())
        with self.assertRaises(ValueError):
            ef.freeze(args[0],[(p.name+":snap",s,s) for p,_ in args[0] for s in (A,B,C)])
        path=args[0][0][0]/"efficiency.json"
        path.write_bytes(path.read_bytes().replace(b"oneTEST-A",b"other"))
        with self.assertRaisesRegex(ValueError,"Grouping changed"):
            ef.report(*args)

    def test_recount_detects_damage(self):
        args=example(self.folder())
        for key in ("fee","before","after","locked"):
            a=linked.evaluate(args[0],args[1],args[3])
            a["local"]["diagnostic"]["runs"][0]["ledger"][0][key]+=1
            with patch.object(linked,"evaluate",return_value=a), self.assertRaises(ValueError):
                ef.report(*args)

    def test_restart(self):
        args=example(self.folder())
        payload = json.dumps([[(str(p),k) for p,k in args[0]],*args[1:]])
        code="""import sys,json
from pathlib import Path
sys.path.insert(0,'.')
import efficiency
refs,*other=json.loads(sys.argv[1])
print(json.dumps(efficiency.report([(Path(p),k) for p,k in refs],*other)))"""
        result=subprocess.check_output([sys.executable,"-I","-B","-c",code,payload],
                                       cwd=Path(__file__).parent)
        self.assertEqual(json.loads(result),ef.report(*args))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        print(json.dumps(ef.report(*example(Path(tmp))),indent=2))
