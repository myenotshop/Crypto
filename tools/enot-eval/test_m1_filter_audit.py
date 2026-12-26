"""Offline checks for M1 filter effects. No strategy selection or price feed."""
from itertools import permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import m1_filter_audit as audit
import test_listing_radar as fixture


def ref(sid, source, value, floor=100, epoch="a", count=1):
    return dict(snapshot=sid, source=source, epoch=epoch, count=count, value=value,
                reject_below=floor, rejected=value < floor)


def minute(*refs, absent=()):
    return audit._minute("COIN#1",60000,{r["snapshot"] for r in refs}.union(absent),refs)


class Effects(TestCase):
    def test_all_small_thresholds_in_both_orders(self):
        for x,y,u,v in product(range(6), repeat=4):
            a,b = ref("s1","X",x,u),ref("s2","Y",y,v)
            # An integer cut separates unequal observations iff in (min,max].
            volume = any(min(x,y)<t<=max(x,y) for t in (u,v))
            rule = any(min(u,v)<=z<max(u,v) for z in (x,y))
            split = a["rejected"] != b["rejected"]
            if split:
                self.assertTrue(volume or rule)
                want = "mixed" if volume and rule else "stream_split" if volume else "rule_split"
            else:
                want = "hidden_stream_split" if volume else "number_only" if x!=y else "equal"
            for first,second in ((a,b),(b,a)):
                row=minute(first,second)
                self.assertEqual(list(row["examples"]),[want])
                self.assertIs(row["decision_split"],split)
                self.assertIs(row["stream_sensitive"],volume)
                self.assertEqual(row["candidates"],int(x>=u)+int(y>=v))

    def test_three_witnesses_may_have_multiple_effects(self):
        rows=[ref("s1","X",99),ref("s2","Y",100),ref("s3","Y",100,101)]
        for order in permutations(rows):
            row=minute(*order)
            self.assertEqual(set(row["examples"]),{"stream_split","rule_split","hidden_stream_split"})
            self.assertEqual(row["checks"],3)
            self.assertEqual(row["candidates"],1)

    def test_epoch_and_equal_turnover_different_counts(self):
        a=ref("s1","X",99)
        b=ref("s2","X",100,epoch="b")
        self.assertEqual(list(minute(a,b)["examples"]),["stream_split"])
        c=ref("s3","Y",99,count=2)
        self.assertEqual(list(minute(a,c)["examples"]),["number_only"])
        with self.assertRaises(ValueError):
            minute(a,ref("s4","X",100))

    def test_repeat_attempts_and_missing_data(self):
        a=ref("s1","X",99)
        b=ref("s2","X",99)
        c=ref("s3","Y",100)
        row=minute(a,b,c,absent=["lost"])
        self.assertEqual((row["planned"],row["checks"],row["rejected"]),(4,3,2))
        self.assertEqual(set(row["examples"]),{"equal","stream_split"})
        self.assertIs(row["decision_split"],True)
        self.assertIs(minute(a,b)["decision_split"],False)
        for partial in (minute(a),minute(a,b,absent=["lost"]),minute(absent=["lost"])):
            self.assertIsNone(partial["decision_split"])
            self.assertIsNone(partial["stream_sensitive"])
        with self.assertRaises(ValueError):
            minute(a,a)
        with self.assertRaises(ValueError):
            minute(dict(a,rejected=False))

    def test_missing_snapshot_stays_in_denominator(self):
        with TemporaryDirectory() as tmp:
            key,src,scans,_=fixture.prepare(Path(tmp))
            args=fixture.PLAN,key,src,scans
            report=audit.diagnose(*args)
            detail=report.pop("filter_audit")
            self.assertEqual(report,audit.listing_radar.diagnose(*args))
            self.assertEqual(detail["planned_minutes"],11)
            self.assertEqual(detail["repeated_minutes"],0)
            scans[fixture.MID.snapshot].path.unlink()
            late=audit.diagnose(*args)["filter_audit"]
            self.assertEqual(late["planned_minutes"],11)
            self.assertEqual(late["status"],"partial")
            self.assertEqual(late["excluded"],{"missing":3})
            self.assertEqual(sum(bool(x["missing"]) for x in late["minutes"]),3)
            self.assertTrue(all(x["decision_split"] is None for x in late["minutes"]))

    def test_roster_unknown_has_no_denominator(self):
        with TemporaryDirectory() as tmp:
            plan=fixture.PLAN
            key=audit.listing_radar.pin(plan)
            src=fixture.capture(Path(tmp),plan,key,[])
            result=audit.diagnose(plan,key,src,{})
            self.assertIsNone(result["filter_audit"]["minutes"])
            self.assertIsNone(result["actual_pairs"])
