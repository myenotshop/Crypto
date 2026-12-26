"""Synthetic replay controls for the paired timing models. No market calls."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import linked
import paired_order
import trial
from test_intent import decision
from test_trial import fx, A, B, C, T, ROLES


class Paired(TestCase):
    def decisions(self, groups, roles, shift=0, *, offsets=None):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        refs, outcomes = [], []
        for i, group in enumerate(groups):
            sid = str(i)
            at = T + (offsets[i] if offsets is not None else i * (60000 + shift))
            d = at + 500
            roster, snap = fx.market(sid, at)
            roster["symbols"] = sorted(s for s, _, _ in group)
            snap["rejected"] = {}
            # Deliberately reverse storage order. The rank is determined by OI.
            snap["candidates"] = [dict(symbol=s,reason="fixture",
                inputs=dict(price=fx.obs(p, at-600),oi=fx.obs(900-j, at-600)))
                for j,(s,p,_) in enumerate(group)][::-1]
            src = root/(sid+".src")
            db = trial.j.Journal(":memory:",clock=lambda: at)
            try:
                db.add(roster)
                db.add(snap)
                head = db.export(src)
            finally:
                db.close()
            quotes = [dict(fx.obs(p,d-300),symbol=s) for s,p,_ in group]
            folder = root/sid
            pin = trial.start(folder,src,head,snap["id"],d,dict.fromkeys(ROLES,"1"),quotes,needs=["oi"])
            for role in ROLES:
                answers = {}
                for s,p,_ in group:
                    choice = roles.get(role,{}).get((i,s),"pass")
                    card = decision(choice,d,p)
                    if choice in ("now", "wait"):
                        card["cancel"]["level"] = max(1,p//2)
                    answers[s] = card
                trial.run(folder,pin,role,lambda _: answers)
            refs.append((folder,pin))
            outcomes.append(dict(snapshot=snap["id"],through_ms=d+60000,
                                 prices={s:q for s,_,q in group},
                                 received_ms={s:d+60000 for s,_,_ in group}))
        return refs, outcomes

    def prepare(self, groups, roles, shift=0, *, offsets=None):
        refs, outcomes = Paired.decisions(self, groups, roles, shift, offsets=offsets)
        frozen = linked.freeze(refs)
        receipts = []
        for data in outcomes:
            receipts.append(linked.release_next(refs,frozen,receipts,lambda:data))
        return refs, frozen, receipts

    def one(self, shift=0, other="pass"):
        groups = [[(A,60,80)],[(A,10,30),(B,50,80)]]
        left = {(0,A):"now",(1,A):"now",(1,B):"now"}
        return self.prepare(groups,{"local":left,"A":{**left,(1,A):other}},shift)

    def test_paired_not_product(self):
        group = self.one()
        result = linked.compare_pair(*group,"local","A")
        self.assertEqual(result["shared"]["net_differences"],[18])
        self.assertEqual(result["separate"]["net_differences"],[-10,18,46])
        a,b = [result["accounts"][k]["diagnostic"]["runs"] for k in ("local","A")]
        witnesses = {(a[i]["net"],b[j]["net"]) for i,j in result["shared"]["run_pairs"]}
        self.assertEqual(witnesses,{(64,46),(36,18)})
        self.assertEqual(linked.compare_pair(*group,"A","local")["shared"]["net_differences"],[-18])
        self.assertEqual(linked.compare_pair(*group,"local","B")["shared"]["net_differences"],[36,64])
        with self.assertRaises(ValueError):
            linked.compare_pair(*group,"local","local")
        with self.assertRaises(ValueError):
            linked.compare_pair(*group,"local","absent")

    def test_two_shared_receipts(self):
        # C before B before A by OI, against alphabetical order.
        groups = [[(C,50,20),(B,30,60)],[(C,50,40),(B,30,40),(A,10,1)]]
        first = {(0,C):"now",(0,B):"now",(1,B):"now"}
        roles = {"local":{**first,(1,A):"now"},"A":{**first,(1,C):"now"}}
        result = linked.compare_pair(*self.prepare(groups,roles),"local","A")
        self.assertEqual(result["shared"]["net_differences"],[-11,0,1,9])
        self.assertEqual(result["separate"]["net_differences"],[-19,-11,-7,-3,0,1,8,9,12])
        for shift,net in [(-1,-11),(1,1)]:
            ctrl = linked.compare_pair(*self.prepare(groups,roles,shift),"local","A")
            for tag in ("shared","separate"):
                self.assertEqual(ctrl[tag]["net_differences"],[net])

    def test_identical_roles_and_missing_choice(self):
        identical = linked.compare_pair(*self.one(other="now"),"local","A")
        self.assertEqual(identical["shared"]["net_differences"],[0])
        self.assertEqual(identical["separate"]["net_differences"],[-28,0,28])
        partial = linked.compare_pair(*self.one(other="unknown"),"local","A")
        self.assertEqual(partial["status"],"incomplete")
        self.assertIsNone(partial["shared"])
        self.assertIsNone(partial["separate"])

    def test_low_price_wait_is_not_an_invalid_card(self):
        group = self.prepare([[(A,9,75)]],{"local":{(0,A):"wait"}})
        result = linked.compare_pair(*group,"local","A")
        self.assertEqual(result["accounts"]["local"]["counts"]["wait"],1)
        self.assertEqual(result["shared"]["net_differences"],[0])
        self.assertEqual(result["separate"]["net_differences"],[0])

    def test_limit_before_matching(self):
        group = self.one()
        with patch.object(paired_order,"MAX_PAIRS",1), patch.object(paired_order,"_project") as run:
            result = linked.compare_pair(*group,"local","A")
            run.assert_not_called()
            self.assertEqual(result["status"],"pair_limit")
            self.assertIsNone(result["shared"])
            self.assertIsNone(result["separate"])

    def test_restart_and_receipt(self):
        refs,frozen,receipts = self.one()
        result = linked.compare_pair(refs,frozen,receipts,"local","A")
        script = """import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import linked
refs,f,r=json.loads(sys.argv[2])
print(json.dumps(linked.compare_pair([(Path(x),p) for x,p in refs],f,r,"local","A")))
"""
        data = json.dumps(([(str(x),p) for x,p in refs],frozen,receipts))
        out = subprocess.check_output([sys.executable,"-I","-B","-c",script,
                                       str(Path(__file__).resolve().parent),data])
        self.assertEqual(json.loads(out),json.loads(json.dumps(result)))
        receipts[0]["outcome_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError,"receipt mismatch"):
            linked.compare_pair(refs,frozen,receipts,"local","A")
