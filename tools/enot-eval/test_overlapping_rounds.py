"""Two independent M1 cuts. No real feed, execution or training."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import equity_grid as eq
import linked
import listing_radar as lr
import test_exit_eligibility as fx
from test_listing_radar import A,B,change
from test_trial import T,ROLES

D1 = T+1500
D2 = T+60700


def run_pair(got=D2+300, deny=True, cash=101, second=D2, deadline=D1+59999,
             deny_b=False, restart=False, grid=False):
    first = replace(fx.FIRST,deadline_ms=deadline)
    next_round = replace(fx.SECOND,at_ms=second-500,open_ms=D1,
                         decision_ms=second,deadline_ms=second+5000)
    plan = replace(fx.PLAN,moments=(first,next_round),
                   grid=eq.Grid(D1,D1+130000,100,500) if grid else None)
    n = int(deny)
    feed = [dict(fx.mark(first.at_ms,0),got_ms=first.at_ms)]
    if deny:
        feed.append(change(1,"stop",A,D1,got))
    feed.append(dict(fx.mark(D1,n),got_ms=got))
    proof_b = max(got,second+700)
    if deny_b:
        n += 1
        feed.append(change(n,"stop",B,second,proof_b))
    feed.append(dict(fx.mark(second,n),got_ms=proof_b))
    for t in (D1,second):
        feed.append(fx.mark(t+60000,n if t+60000>=second else int(deny)))
    feed.sort(key=lambda x:x["got_ms"])
    with TemporaryDirectory() as tmp, patch.object(fx,"PLAN",plan), patch.object(linked,"INITIAL",cash):
        root = Path(tmp)
        key,src,scans,rc = fx.prepare(root,feed)
        done = []
        for m,s,px in ((first,A,100),(next_round,B,80)):
            q = m.decision_ms+60000
            data = dict(snapshot=m.snapshot,through_ms=q,prices={s:px},received_ms={s:q+200})
            done.append(lr.release_next(plan,key,src,scans,rc,done,lambda:data))
        r = lr.compare(plan,key,src,scans,rc,done)
        if restart:
            refs = [[s.head,s.ref[1]] for s in scans.values()]
            payload = json.dumps([key,src.head,src.prefixes,refs,rc,done])
            fresh = fx.restore(root,payload)
            if json.dumps(fresh,sort_keys=True)!=json.dumps(r,sort_keys=True):
                raise AssertionError("Changed replay")
        return r


class Overlap(TestCase):
    def test_tied_and_late(self):
        for lag,expected in ((-1,[(89,2)]),(0,[(101,0),(89,2)]),(1,[(101,0)]),(300,[(101,0)])):
            r = run_pair(D2+lag,restart=lag==0)
            self.assertEqual(r["ledger_basis"],"retrospective")
            self.assertEqual([x["selection"]["rule"]["end_ms"] for x in r["coverage"]],[T,T+60000])
            self.assertEqual(r["shared"][0]["accounts"][0]["cash"],89)
            for role in ROLES:
                accounts = [v["accounts"][role] for v in r["entry_round"]["variants"]]
                self.assertEqual([(v["settled"]["cash"],v["settled"]["fees"]) for v in accounts],expected)
                for v in accounts:
                    self.assertEqual(v["released"][0]["at_ms"],D2+lag)
                    self.assertEqual(v["released"][0]["fee"],0)
                    b = v["decisions"][1]
                    self.assertEqual((b["at_ms"],b["free_before"]),(D2,10 if b["action"]=="skip" else 101))

    def test_same_prefix(self):
        attempts = []
        for deny,final in ((False,109),(True,101)):
            a = run_pair(deny=deny)["entry_round"]["variants"][0]["accounts"]["local"]
            self.assertEqual(a["settled"]["cash"],final)
            self.assertEqual(a["decisions"][1]["action"],"skip")
            attempts.append(a["decisions"])
        self.assertEqual(*attempts)

    def test_cutoff(self):
        for gap,expected in ((59998,[101]),(59999,[101,89]),(60000,[89])):
            r = run_pair(D1+59999,second=D1+gap)
            self.assertEqual([v["accounts"]["local"]["settled"]["cash"]
                              for v in r["entry_round"]["variants"]],expected)
        r = run_pair(deadline=D2+200)
        self.assertEqual(r["status"],"unproven_entry")
        a = r["entry_round"]["variants"][0]["accounts"]["local"]
        self.assertIsNone(a["settled"])
        self.assertEqual(a["released"],[])
        self.assertEqual(a["decisions"][1]["action"],"skip")

    def test_both_reserves(self):
        for deny,deny_b,total,fees in ((True,False,170,2),(False,False,178,4),(True,True,182,0)):
            a = run_pair(cash=182,deny=deny,deny_b=deny_b)["entry_round"]["variants"][0]["accounts"]["local"]
            self.assertEqual([d["free"] for d in a["decisions"]],[91,0])
            self.assertEqual((a["settled"]["cash"],a["settled"]["fees"]),(total,fees))

    def test_grid_only_counts_started_reserves(self):
        a = run_pair(cash=182,grid=True)["entry_round"]["variants"][0]["accounts"]["local"]
        nodes = {n["at_ms"]:n for n in a["valuation"]["nodes"]}
        for at,free,reserved in ((D1,91,91),(D2-100,91,91),(D2,0,182),(D2+300,91,91),(D2+700,91,0)):
            self.assertEqual((nodes[at]["free"],nodes[at]["reserved"]),(free,reserved))
        self.assertEqual(nodes[D1]["entry_proof_ms"],D2+300)
        self.assertIsNone(nodes[D1]["equity_by_deadline"])

    def test_both_sale_orders(self):
        r = run_pair(deny=False,second=D1+60200,restart=True)
        self.assertEqual(r["entry_round"]["status"],"credit_batches")
        for role in ROLES:
            accounts = [v["accounts"][role] for v in r["entry_round"]["variants"]]
            self.assertEqual([(a["decisions"][1]["free_before"],a["settled"]["cash"])
                              for a in accounts],[(10,109),(109,97)])
