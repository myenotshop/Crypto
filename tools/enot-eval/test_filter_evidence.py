"""Synthetic observations only. Thresholds here are fixtures."""
from dataclasses import replace
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

import audit_schedule as audit
import filter_evidence as ev
import radar_rehearsal as radar
import trial
from test_trial import A,B,C,D,T,fx

X = "TEST-D"
U = (A,B,C,X)
RULE = ev.Rule("synthetic-volume",100,60000)
W = radar.Window("x:snap",D,U,D-30000,"synthetic-list",None,RULE)
PLAN = audit.Schedule("evidence",(W,))


def ob(ident,sym,value,offset=-300):
    return dict(id=ident,symbol=sym,value=value,event_ms=T+offset-100,
                available_ms=T+offset,source=RULE.source)


class Evidence(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pin = radar.pin(PLAN)
        self.roster,self.snap = fx.market("x",T)
        self.base = [ob(s,s,150) for s in (A,B,C)]
        self.used = {s:s for s in U}

    def probe(self, tail, cite=X, *, rule=RULE, snap_id="x:snap", at=T, base=None):
        raw = ev.encode(rule,snap_id,at,(self.base if base is None else base)+tail,
                        {**self.used,X:cite})
        proof = self.root/"proof"
        proof.write_bytes(raw)
        snap = dict(self.snap,filter_head=trial.digest(raw))
        return ev.replay(RULE,U,snap,proof)["classes"]

    def test_128_combinations(self):
        correct = 0
        for v1,v2,t,cite in product((80,99,100,120),(80,99,100,120),(-200,0,1,200),(X,"other")):
            result = self.probe([ob(X,X,v1),ob("other",X,v2,t)],cite)[X]
            expected = ("other",v2) if t<=0 else (X,v1)
            self.assertEqual(result=="confirmed",cite==expected[0] and expected[1]<100)
            correct += result=="confirmed"
        self.assertEqual(correct,32)

    def test_missing_future_and_falsely_included(self):
        low = ob(X,X,80)
        self.assertEqual(self.probe([],None)[X],"no_data")
        self.assertEqual(self.probe([ob(X,X,120)])[X],"refuted")
        self.assertEqual(self.probe([ob(X,X,80,1)])[X],"after_decision")
        self.assertEqual(self.probe([low],base=[ob(A,A,80)]+self.base[1:])[A],"refuted")
        self.assertEqual(self.probe([dict(low,event_ms=T-60000)])[X],"confirmed")
        self.assertEqual(self.probe([dict(low,event_ms=T-60001)])[X],"no_data")

    def test_invalid_receipt_and_ambiguous_ties(self):
        low = ob(X,X,80)
        for kw in (dict(at=T+1),dict(snap_id="other"),dict(cite=C),dict(cite=None),
                   dict(rule=replace(RULE,reject_below=130))):
            self.assertEqual(self.probe([low],**kw)[X],"invalid_evidence")
        for changed in (dict(value=True),dict(source="other"),dict(event_ms=T+1)):
            self.assertEqual(self.probe([dict(low,**changed)])[X],"invalid_evidence")
        high = ob("other",X,120)
        for tail in ([low,low],[low,high],[high,low]):
            self.assertEqual(self.probe(tail)[X],"invalid_evidence")

    def empty(self, val, *, proof=True, missing=False, future=False):
        snap = dict(self.snap,candidates=[],rejected=dict.fromkeys(U,ev.LABEL))
        file = self.root/"raw"
        if proof:
            rows = [ob(s,s,80) for s in (A,B,C)]
            if not missing:
                rows.append(ob(X,X,val,200 if future else -300))
            raw = ev.encode(RULE,W.snapshot,T,rows,{**self.used,X:None if missing else X})
            file.write_bytes(raw)
            snap["filter_head"] = trial.digest(raw)
        path = self.root/("scan"+str(len(list(self.root.iterdir()))))
        db = trial.j.Journal(":memory:",clock=lambda:T+400)
        try:
            db.add(self.roster)
            db.add(snap)
            return {W.snapshot:radar.Scan(path,db.export(path),proof=file if proof else None)}
        finally:
            db.close()

    def test_counterexample_and_restart(self):
        scans = self.empty(80)
        rc = radar.freeze(PLAN,self.pin,scans,[])
        r = radar.compare(PLAN,self.pin,scans,rc,[])
        self.assertTrue(r["counts"]["selection_verified"])
        self.assertEqual(r["counts"]["selection"]["rejected"]["confirmed"],4)
        scans[W.snapshot].proof.write_bytes(b"{}")
        loader = Mock()
        with self.assertRaisesRegex(ValueError,"filter_blocked"):
            radar.release_next(PLAN,self.pin,scans,rc,[],loader)
        loader.assert_not_called()
        bad = self.empty(120)
        stats = radar.coverage_counts(PLAN,self.pin,bad)
        self.assertEqual(stats["selection"]["rejected"]["refuted"],1)
        with self.assertRaisesRegex(ValueError,"filter_blocked"):
            radar.freeze(PLAN,self.pin,bad,[])

    def test_four_sources_same_reason_and_different_outcomes(self):
        heads = set()
        for value, options, tag in [(80,{},"confirmed"),(120,{},"refuted"),
                (80,{"missing":True},"no_data"),(80,{"future":True},"after_decision")]:
            scans = self.empty(value,**options)
            heads.add(scans[W.snapshot].head)
            row, = radar.inspect(PLAN,self.pin,scans)
            self.assertEqual(row["selection"]["classes"][X],tag)
            if tag!="confirmed":
                with self.assertRaisesRegex(ValueError,"filter_blocked"):
                    radar.freeze(PLAN,self.pin,scans,[])
        self.assertEqual(len(heads),4)

    def test_legacy_counts_never_prove_selection(self):
        scans = self.empty(80,proof=False)
        with self.assertRaisesRegex(ValueError,"filter_blocked"):
            radar.freeze(PLAN,self.pin,scans,[])
        legacy = replace(PLAN,slots=(replace(W,rule=None),))
        c = radar.coverage_counts(legacy,radar.pin(legacy),scans)
        self.assertFalse(c["selection_verified"])
        self.assertEqual(c["selection"]["rejected"]["unproven"],4)
        with self.assertRaisesRegex(ValueError,"Schedule changed"):
            radar.freeze(legacy,self.pin,scans,[])
