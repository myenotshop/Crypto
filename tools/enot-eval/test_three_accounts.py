"""Synthetic compatibility, disclosure and restart checks for ACK 189."""
import json
from pathlib import Path
import subprocess
import sys
from unittest import TestCase
from unittest.mock import patch

import linked
import paired_order
import test_paired_order as fixture
from test_trial import A, B, C, ROLES


HOLD = [(A,30,40),(B,30,45),(C,30,50)]
PAIRS = ((A,B),(B,C),(C,A))


def positions(*extra):
    return {role:dict.fromkeys([(0,s) for s in symbols]+list(extra),"now")
            for role,symbols in zip(ROLES,PAIRS,strict=True)}


class Three(TestCase):
    def prepare(self, *args, **kwargs):
        return fixture.Paired.prepare(self, *args, **kwargs)

    def ring(self, shift=0):
        return self.prepare([HOLD, [(A,20,30)]],positions((1,A)),shift)

    def test_cycle_with_same_totals(self):
        group = self.ring()
        result = linked.compare_three(*group)
        self.assertEqual(result["roles"], ROLES)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(len(result["shared"]["run_triples"]), 8)
        indices = result["separate"]["run_triples"]
        self.assertEqual(len(indices),62)
        self.assertNotIn((2,2,1),indices)
        self.assertNotIn((1,1,2),indices)
        self.assertEqual(result["separate"]["net_triples"],[(29,39,34)])
        for i,j in ((0,1),(1,2),(0,2)):
            pair = linked.compare_pair(*group,ROLES[i],ROLES[j])
            for mode in ("shared","separate"):
                self.assertEqual({(ix[i],ix[j]) for ix in result[mode]["run_triples"]},
                                 set(pair[mode]["run_pairs"]))

    def test_sums_do_not_identify_journals(self):
        data = [[(A,44,61),(B,49,66)],[(A,60,81)]]
        roles = {role:dict.fromkeys([(0,s) for s in held]+[(1,A)],"now")
                 for role,held in zip(ROLES,[(B,),(A,B),(A,)],strict=True)}
        result = linked.compare_three(*self.prepare(data,roles))
        self.assertNotIn((15,49,15),result["shared"]["net_triples"])
        self.assertIn((15,30,15),result["shared"]["net_triples"])
        self.assertIn((15,49,15),result["separate"]["net_triples"])
        data = [[(A,20,47),(B,24,27),(C,42,65)],[(A,75,66),(B,23,116)]]
        result = linked.compare_three(*self.prepare(data,positions((1,A),(1,B))))
        self.assertNotIn((15,11,35),result["separate"]["net_triples"])
        self.assertEqual(len(result["separate"]["run_triples"]),675)

    def test_simultaneous_snapshots_and_controls(self):
        roles = positions()
        groups = [HOLD]
        for i,(role,symbol) in enumerate(zip(ROLES,(A,B,C),strict=True),1):
            groups.append([(symbol,20,30)])
            roles[role][i,symbol] = "now"
        for delta in (-1,0,1):
            group = self.prepare(groups,roles,offsets=[0]+[60000+delta]*3)
            result = linked.compare_three(*group)
            for mode in ("shared","separate"):
                indices = result[mode]["run_triples"]
                self.assertEqual(len(indices),62 if not delta else 1)
                self.assertNotIn((2,2,1),indices)

    def test_no_entry_and_unknown_are_distinct(self):
        data = [[(A,30,40)]]
        result = linked.compare_three(*self.prepare(data,{"A":{(0,A):"now"}}))
        self.assertEqual(result["shared"]["net_triples"],[(0,8,0)])
        self.assertEqual(result["shared"]["run_triples"],[(0,0,0)])
        group = self.prepare(data,{"B":{(0,A):"unknown"}})
        result = linked.compare_three(*group)
        self.assertEqual(result["status"],"incomplete")
        self.assertIsNone(result["shared"])
        self.assertIsNone(result["separate"])
        self.assertEqual(result["accounts"]["B"]["counts"]["unknown"],1)

    def test_limit_checks_product_before_enumeration(self):
        group = self.ring()
        with patch.object(paired_order,"MAX_TRIPLES",63), patch.object(paired_order,"_matches") as match:
            result = linked.compare_three(*group)
            self.assertEqual(result["status"], "triple_limit")
            self.assertIsNone(result["shared"])
            self.assertIsNone(result["separate"])
            match.assert_not_called()
        with patch.object(paired_order,"MAX_TRIPLES",64):
            self.assertEqual(linked.compare_three(*group)["status"],"complete")

    def test_restart_and_tamper(self):
        refs,frozen,receipts = self.ring()
        result = linked.compare_three(refs,frozen,receipts)
        script = """import json,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import linked
refs,f,r=json.loads(sys.argv[2])
print(json.dumps(linked.compare_three([(Path(x),p) for x,p in refs],f,r)))
"""
        data = json.dumps(([(str(x),p) for x,p in refs],frozen,receipts))
        out = subprocess.check_output([sys.executable,"-I","-B","-c",script,
                                       str(Path(__file__).resolve().parent),data])
        self.assertEqual(json.loads(out),json.loads(json.dumps(result)))
        with self.assertRaisesRegex(ValueError,"Unacknowledged outcome"):
            linked.compare_three(refs,frozen,receipts[:-1])
        receipts[1]["outcome_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError,"receipt mismatch"):
            linked.compare_three(refs,frozen,receipts)
