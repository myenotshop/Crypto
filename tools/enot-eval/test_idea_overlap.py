"""Rehearsal cases for repeated entries with no assumption on exit ordering."""
from unittest import TestCase
from unittest.mock import Mock, patch
import json
import audit_schedule as audit
import efficiency
import radar_rehearsal as radar
import test_paired_order as paired
import trial
import tick_horizon
from test_trial import D


class Overlap(TestCase):
    def prepare(self, price=40, step=60000, role="local", wait=None):
        plan = audit.Schedule("overlap",tuple(
            radar.Window(f"{i}:snap",d,("S",),d-1000,"synthetic-list",None) for i,d in enumerate((D,D+step))))
        pin = radar.pin(plan)
        roles = {role:{(0,"S"):"now",(1,"S"):"now"}}
        start = trial.start
        def begin(*args, **kwargs):
            if wait is not None:
                kwargs.update(outcome_source=tick_horizon.SOURCE,tape_wait_ms=wait)
            return start(*args,**kwargs)
        with patch.object(trial,"start",begin):
            refs, data = paired.Paired.decisions(self, [[("S",price,price+5)],
                 [("S",price,price+3)]], roles, offsets=[0,step])
        scans = {s.snapshot:radar.Scan(f.parent/(str(i)+".src"),trial._plan(f,k)["head"],(f,k))
                 for i,(s,(f,k)) in enumerate(zip(plan.slots,refs,strict=True))}
        ids = [(s.snapshot,"S","same") for s in plan.slots]
        return (plan,pin,scans),refs,ids,data

    def play(self, price=40, delay=0, role="local", distinct=False):
        args,refs,ids,data = self.prepare(price,role=role)
        if distinct:
            ids[1] = ("1:snap","S","other")
        warnings = efficiency.preview(refs,ids)
        receipt = radar.freeze(*args,ids)
        self.assertEqual(bool(warnings),not distinct)
        self.assertEqual(json.loads((refs[0][0]/"efficiency.json").read_bytes())["warnings"],warnings)
        data[0]["received_ms"]["S"] += delay
        out = []
        for row in data:
            out.append(radar.release_next(*args,receipt,out,lambda:row))
        r = radar.compare(*args,receipt,out)
        self.assertEqual(r["overlap_warnings"],warnings)
        return r

    def test_same_money_different_idea_validity_for_b(self):
        r = self.play(role="B")
        self.assertEqual(r["status"],"partial_ideas")
        for mode in ("shared","separate"):
            self.assertEqual(len(r[mode]),2)
            self.assertEqual({w["idea_counts_valid"] for w in r[mode]},{True,False})
            for w in r[mode]:
                x,y,b = w["accounts"]
                self.assertEqual((x["ideas"],y["ideas"]),(0,0))
                self.assertEqual((b["net"],b["cash"],b["fees"],b["trades"],b["net_per_trade"]),
                                 (4,105,4,2,"2"))
                self.assertEqual(len(b["ledger"]),4)
                if w["idea_counts_valid"]:
                    self.assertEqual((b["ideas"],b["net_per_idea"]),(1,"4"))
                else:
                    self.assertEqual((b["ideas"],b["net_per_idea"]),(None,None))
                    self.assertEqual(b["overlaps"][0]["opened"],[["0:snap","S"]])

    def test_skip_does_not_overlap_and_new_key_counts_separately(self):
        r = self.play(price=60,delay=1)
        self.assertEqual(r["status"],"complete")
        m = r["shared"][0]["accounts"][0]
        self.assertEqual((m["ideas"],m["capital_skips"],m["requested"]),(1,1,2))
        r = self.play(distinct=True,delay=1)
        self.assertEqual(r["shared"][0]["accounts"][0]["ideas"],2)

    def test_tape_cut_is_inclusive_and_preview_never_writes(self):
        for step in (65000,65001):
            _,refs,ids,_ = self.prepare(step=step,wait=5000)
            self.assertEqual(bool(efficiency.preview(refs,ids)),step==65000)
            self.assertFalse((refs[0][0]/"cohort.json").exists())

    def test_changed_policy_stops_loader(self):
        args,refs,ids,_ = self.prepare()
        receipt = radar.freeze(*args,ids)
        loader = Mock()
        with patch.object(efficiency,"POLICY","changed"), self.assertRaisesRegex(ValueError,"policy"):
            radar.release_next(*args,receipt,[],loader)
        loader.assert_not_called()
