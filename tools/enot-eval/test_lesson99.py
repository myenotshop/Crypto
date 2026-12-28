import unittest
from lesson99 import score, unique_pairs

def fixture(n=100):
    ids=dict(lesson="L1",source="s1",rubric="r1",exam="holdout1",model="m1")
    cases=[dict(episode=str(k),expected=dict(mark="H@3",decision="abstain" if k%2 else "wait")) for k in range(n)]
    return (dict(ids,skills=["mark","decision"],cases=cases),
            dict(ids,answers={c["episode"]:dict(c["expected"]) for c in cases}))

class TestLesson99(unittest.TestCase):
    def test_exact_threshold(self):
        p,r=fixture()
        del r["answers"]["0"]
        out=score(p,r)
        self.assertEqual((out["status"],len(out["errors"])),("score_met_review_required",2))
    def test_cannot_hide_weak_skill_in_mean(self):
        p,r=fixture()
        for i in ("0","2"):r["answers"][i]["decision"]="abstain"
        out=score(p,r)
        self.assertEqual((out["correct"],out["total"],out["status"]),(198,200,"blocked"))
    def test_no_rounding(self):
        p,r=fixture(999)
        for k in range(10):del r["answers"][str(k)]
        self.assertEqual(score(p,r)["status"],"blocked")
    def test_missing_and_false_mark(self):
        p,r=fixture()
        r["answers"]["0"]["mark"]="H@3,H@5"
        del r["answers"]["1"]["mark"]
        self.assertEqual(score(p,r)["status"],"blocked")
    def test_empty_exam(self):
        with self.assertRaises(ValueError):score(*fixture(0))
    def test_unknown_skill(self):
        p,r=fixture()
        p["skills"].append("context")
        with self.assertRaises(ValueError):score(p,r)
    def test_duplicates(self):
        p,r=fixture()
        p["cases"].append(p["cases"][0])
        with self.assertRaises(ValueError):score(p,r)
        with self.assertRaises(ValueError):unique_pairs([("a",1),("a",2)])
    def test_mixed_sources(self):
        for k in ("model","lesson","source","exam","rubric"):
            p,r=fixture()
            r[k]="different"
            with self.assertRaises(ValueError):score(p,r)
    def test_empty_answers(self):
        p,r=fixture()
        r["answers"]={}
        self.assertEqual(score(p,r)["correct"],0)
    def test_extra_response(self):
        p,r=fixture()
        r["answers"]["extra"]={}
        with self.assertRaises(ValueError):score(p,r)
    def test_allowed_alternatives(self):
        p,r=fixture()
        for e in p["cases"]: e["expected"]["mark"]=["A","B"]
        for v in r["answers"].values():v["mark"]="B"
        self.assertEqual(score(p,r)["correct"],200)
        for v in r["answers"].values():v["mark"]="A,B"
        self.assertEqual(score(p,r)["status"],"blocked")
    def test_unresolved_only_affects_one_label(self):
        p,r=fixture(101)
        p["minimum"]={"mark":100}
        del p["cases"][0]["expected"]["mark"]
        p["cases"][0]["unresolved"]={"mark":"two scales"}
        r["answers"]["0"]["decision"]="wrong"
        out=score(p,r)
        self.assertEqual((out["correct"],out["total"],len(out["review"])),(200,201,1))
        self.assertEqual(out["status"],"score_met_review_required")
        p["minimum"]["mark"]=101
        self.assertEqual(score(p,r)["shortfall"],{"mark":1})
        self.assertEqual(score(p,r)["status"],"blocked")
        del p["minimum"]
        with self.assertRaises(ValueError):score(p,r)
    def test_no_double_grading(self):
        p,r=fixture()
        p["cases"][0]["unresolved"]={"mark":"conflict"}
        p["minimum"]={"mark":90}
        with self.assertRaises(ValueError):score(p,r)
    def test_unknown_for_all_does_not_pass(self):
        p,r=fixture(2)
        for c in p["cases"]:
            c["unresolved"]={"mark":"two scales"}
            del c["expected"]["mark"]
        p["minimum"]={"mark":1}
        self.assertEqual(score(p,r)["status"],"blocked")
    def test_no_blanket_abstention(self):
        p,r=fixture()
        for a in r["answers"].values():a["decision"]="abstain"
        self.assertEqual(score(p,r)["by_skill"]["decision"]["correct"],50)
