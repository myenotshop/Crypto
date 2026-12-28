import copy
import json
from pathlib import Path
import random
import unittest
from transition import build_manifest, revalidate_manifest, InvalidSnapshot

DATA = json.loads(Path(__file__).with_name("events.json").read_text())
BASE = build_manifest(DATA)


class TestTransition(unittest.TestCase):
    def mutate(self, num, **kwargs):
        data = copy.deepcopy(DATA)
        next(r for r in data if r["number"] == num).update(kwargs)
        return data

    def bad(self, data):
        with self.assertRaises(InvalidSnapshot):
            build_manifest(data)

    def test_pinned_counts(self):
        self.assertEqual(BASE["summary"],{
            "cycles":88,"ask_to_ack_s":10541,"ack_to_next_s":39238,"total_s":49779,
            "after_ack_fraction":39238/49779,"median_ask_to_ack_s":117.0,
            "median_ack_to_next_s":294.0})
        self.assertEqual(len(BASE["other_pr_numbers"]),138)
        self.assertEqual([x["number"] for x in BASE["service"]],[786,788])
        self.assertEqual(BASE["series_boundary"]["number"],1101)
        self.assertFalse(BASE["authorization"])
        self.assertEqual(len(BASE["cycles"]),88)

    def test_permutation(self):
        rows=copy.deepcopy(DATA)
        random.Random(42).shuffle(rows)
        self.assertEqual(BASE,build_manifest(rows))

    def test_missing(self):
        self.bad(DATA[:-1])

    def test_duplicate_closed_pr_number(self):
        self.bad(self.mutate(786,number=785,state="closed"))

    def test_duplicate_closed_identity(self):
        self.bad(self.mutate(792,title=DATA[0]["title"],head=DATA[0]["head"],state="closed"))

    def test_foreign_actor(self):
        self.bad(self.mutate(787,author_id=123))

    def test_foreign_login(self):
        self.bad(self.mutate(787,author="someone"))

    def test_foreign_repo(self):
        self.bad(self.mutate(787,repo=1))

    def test_wrong_branch(self):
        self.bad(self.mutate(785,head="other"))

    def test_wrong_base(self):
        self.bad(self.mutate(785,base="dev"))

    def test_bad_id(self):
        self.bad(self.mutate(785,title="ENOT-HM-ASK HM-V1-"+"9"*49))

    def test_bad_sha(self):
        self.bad(self.mutate(787,head_sha="0"*39))

    def test_ack_before_ask_time(self):
        self.bad(self.mutate(787,created_at="2026-12-27T22:05:59Z"))

    def test_overlapping(self):
        self.bad(self.mutate(787,title="ENOT-HM-ASK HM-V1-99999",head="enot-hm-ask-HM-V1-99999"))

    def test_stale_sha(self):
        fresh=self.mutate(787,head_sha="f"*40)
        self.assertNotEqual(build_manifest(fresh)["snapshot_digest"],BASE["snapshot_digest"])
        with self.assertRaises(InvalidSnapshot):
            revalidate_manifest(BASE,fresh)

    def test_altered_manifest(self):
        corrupt=copy.deepcopy(BASE)
        corrupt["authorization"]=True
        with self.assertRaises(InvalidSnapshot):
            revalidate_manifest(corrupt,DATA)

    def test_exact_fresh(self):
        self.assertEqual(revalidate_manifest(BASE,DATA),BASE)

    def test_body_refused(self):
        self.bad(self.mutate(787,body="untrusted text"))

    def test_closed_pair_allowed(self):
        result=build_manifest(self.mutate(787,state="closed"))
        self.assertEqual(result["summary"], BASE["summary"])
        self.assertFalse(result["authorization"])
        with self.assertRaises(InvalidSnapshot):
            revalidate_manifest(BASE,self.mutate(787,state="closed"))

    def test_service_not_counted(self):
        self.assertNotIn(786,[x["ask"]["number"] for x in BASE["cycles"]])
        self.assertNotIn(788,[x["ack"]["number"] for x in BASE["cycles"]])

    def test_wrong_pair_unique(self):
        self.bad(self.mutate(787,title="ENOT-HM-ACK HM-V1-99999"))

    def test_invalid_timestamp(self):
        self.bad(self.mutate(787,created_at="2026-02-30T00:00:00Z"))


if __name__=="__main__":
    unittest.main()
