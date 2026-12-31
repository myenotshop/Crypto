"""Синтетические подмены. Для запуска из этой папки: python3 -B -m unittest -v test_check"""
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from check import VERSION, check, frozen, parse


def sample(i=1,skill=7):
    mark=dict(label="BOS",tf="15m",point="2026-12-01T02:00:00Z",confirm="2026-12-01T04:00:00Z",price="113.75")
    return dict(id=str(i),family=f"f{i}",symbol=f"TEST{i}",source="synthetic",tf="15m",
                direction="down",skill=skill,tick="0.25",visible="2026-12-01T00:00:00Z",
                start="2026-12-01T03:00:00Z",end="2026-12-01T04:15:00Z",
                reviews=[dict(by=person,reason="test "+person,state="clear",expected=mark.copy())
                         for person in ("A","B")])


def plan(*cases):
    return dict(version=VERSION,source_checked=False,used_families=[],cases=list(cases))


def send(c,**changes):
    return dict(id=c["id"],marks=[dict(c["reviews"][0]["expected"],**changes)])


def mock(n):
    cases = [sample(i) for i in range(n)]
    replies = [send(c) for c in cases]
    return plan(*cases),replies


class Tests(unittest.TestCase):
    def setUp(self):
        self.c = sample()
        self.p = plan(self.c)
        self.a = send(self.c)

    def counts(self,*rows):
        val = check(self.p,list(rows))
        self.assertEqual(val["total"],val["by_skill"]["7"])
        return val["total"]

    def test_missing(self):
        for payload in ([],[dict(id="1",marks=[])]):
            self.assertEqual(self.counts(*payload)["omission"],1)

    def test_wrong(self):
        for changes in (dict(label="CONF"),dict(tf="1h"),dict(point="2026-12-01T02:15:00Z"),
                        dict(confirm="2026-12-01T03:45:00Z"),dict(price="113.50"),dict(price="113.751")):
            row=self.counts(send(self.c,**changes))
            self.assertEqual((row["replacement"],row["denominator"]),(1,1))

    def test_equivalent(self):
        row=self.counts(send(self.c,point="2026-12-01T04:00:00+02:00",price="113.750"))
        self.assertEqual(row["correct"],1)

    def test_double(self):
        self.assertEqual(self.counts(self.a,self.a)["extra"],1)
        self.a["marks"] *= 3
        self.assertEqual(self.counts(self.a)["extra"],2)

    def test_permuted(self):
        bad=send(self.c,label="CONF")
        self.assertEqual(self.counts(bad,self.a),self.counts(self.a,bad))
        self.assertEqual(self.counts(bad,bad)["replacement"],1)
        self.assertEqual(self.counts(bad,bad)["extra"],1)

    def test_wait(self):
        for r in self.c["reviews"]:
            r["expected"]=dict(label="WAIT",tf="15m")
        self.assertEqual(self.counts()["omission"],1)
        v=self.counts(send(self.c),self.a)
        self.assertEqual((v["correct"],v["replacement"],v["extra"],v["denominator"]),(0,1,0,1))
        self.assertEqual(self.counts(send(self.c))["correct"],1)
        self.assertEqual(self.counts(self.a)["replacement"],1)

    def test_threshold(self):
        for n,expected in [(99,False),(100,True),(101,True)]:
            p,a=mock(n)
            v=check(p,a[1:])
            self.assertIs(v["total"]["at_least_99"],expected)
            self.assertEqual("7" in v["below_proposed_size"],n<100)
            self.assertIsNone(v["by_skill"]["1"]["at_least_99"])
        self.assertFalse(check(p,a+[a[0],a[0]])["total"]["at_least_99"])

    def test_all_skills(self):
        p,a = mock(1200)
        for j,c in enumerate(p["cases"]):
            c["skill"]=j//100+1
        v=check(p,a[2:])
        self.assertTrue(v["total"]["at_least_99"])
        self.assertFalse(v["by_skill"]["1"]["at_least_99"])
        self.assertTrue(v["source_or_reviews_incomplete"])
        self.assertEqual(v["below_proposed_size"],[])
        self.assertEqual(v["groups"]["source"]["synthetic"],v["total"])
        self.assertEqual(v["groups"]["tf"]["15m"],v["total"])
        self.assertEqual(v["groups"]["direction"]["down"],v["total"])

    def test_family(self):
        for k in ("family","symbol","id"):
            other=sample(2)
            other[k]=self.c[k]
            with self.assertRaises(ValueError):
                check(plan(self.c,other),[])
        self.p["used_families"]=["f1"]
        with self.assertRaises(ValueError):
            check(self.p,[])

    def test_two_opinions(self):
        for mut in (dict(by="a"),dict(reason=""),dict(expected=dict(label="WAIT",tf="15m")),
                    dict(state="disputed")):
            p=deepcopy(self.p)
            p["cases"][0]["reviews"][1].update(mut)
            with self.assertRaises(ValueError):
                check(p,[])
        self.c["reviews"].pop()
        with self.assertRaises(ValueError):
            check(self.p,[])

    def test_questionable(self):
        self.p["source_checked"]=True
        for state in ("disputed","outside","unchecked"):
            for r in self.c["reviews"]:
                r.pop("expected",None)
                r["state"]=state
            v=check(self.p,[self.a])
            self.assertEqual(v["total"][state],1)
            self.assertEqual(v["total"]["denominator"],0)
            self.assertIs(v["source_or_reviews_incomplete"],state=="unchecked")

    def test_future_and_scale(self):
        for change in (dict(confirm=self.c["end"]),dict(point="2026-12-01T02:01:00Z"),
                       dict(tf="1h"),dict(price="113.99"),dict(point="2026-12-01T02:00:00")):
            p=deepcopy(self.p)
            for r in p["cases"][0]["reviews"]:
                r["expected"].update(change)
            with self.assertRaises(ValueError):
                check(p,[])

    def test_frozen(self):
        data=json.dumps(self.p).encode()
        digest=sha256(data).hexdigest()
        self.assertEqual(frozen(data,digest,b"[]")["plan_sha256"],digest)
        with self.assertRaises(ValueError):
            frozen(data.replace(b"BOS",b"CONF"),digest,b"[]")

    def test_malformed(self):
        with self.assertRaises(ValueError):
            parse(b'{"id":1,"id":2}')
        with self.assertRaises(ValueError):
            check(self.p,[dict(id="unknown",marks=[])])
        with self.assertRaises(ValueError):
            check(self.p,[send(self.c,price=113.75)])
