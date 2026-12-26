"""Interrupted publication of the frozen idea map, one local writer."""
from unittest import TestCase
from unittest.mock import patch
import audit_schedule as audit
import test_audit_schedule as fx
import test_paired_order as paired
import trial


class Recovery(TestCase):
    def prepare(self):
        plan = fx.setup_plan([("S",),("S",)],[0,120000])
        pin = audit.pin(plan)
        refs,data = paired.Paired.decisions(self, [[("S",40,45)],[("S",40,43)]],
            {"local":{(0,"S"):"now",(1,"S"):"now"}},offsets=[0,120000])
        return (plan,pin,refs), [(s.snapshot,"S","repeat") for s in plan.slots], data

    def test_retry_at_every_publish_boundary(self):
        save = trial.persist
        for stop in range(3):
            with self.subTest(stop=stop):
                args, ids, data = self.prepare()
                refs = args[2]
                written = []
                def interrupted(path,raw):
                    save(path,raw)
                    written.append(path)
                    if len(written)==stop+1:
                        raise OSError("interrupted")
                with patch.object(trial,"persist",side_effect=interrupted), self.assertRaises(OSError):
                    audit.freeze(*args,ids)
                self.assertEqual(written[0],refs[0][0]/"efficiency.json")
                with self.assertRaisesRegex(ValueError,"sealed"):
                    audit.freeze(*args,fx.assignments(args[0]))
                self.assertEqual(sum((f/"cohort.json").exists() for f,_ in refs),stop)
                self.assertFalse(any((f/"outcome.started").exists() for f,_ in refs))
                rc = audit.freeze(*args,ids[::-1])
                self.assertEqual(rc,audit.freeze(*args,ids))
                receipts = []
                for item in data:
                    receipts.append(audit.release_next(*args,rc,receipts,lambda:item))
                m = audit.compare(*args,rc,receipts)["shared"][0]["accounts"][0]
                self.assertEqual((m["trades"],m["ideas"],m["net"],m["net_per_idea"]),(2,1,4,"4"))

    def test_missing_binding_does_not_permit_regrouping(self):
        args,ids,_ = self.prepare()
        audit.freeze(*args,ids)
        (args[2][0][0]/"efficiency.json").unlink()
        with self.assertRaisesRegex(ValueError,"Missing prior grouping"):
            audit.freeze(*args,fx.assignments(args[0]))

    def test_conflict_in_suffix_cannot_strand_a_new_prefix(self):
        args,ids,_ = self.prepare()
        first,last = (f for f,_ in args[2])
        (last/"cohort.json").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError,"sealed"):
            audit.freeze(*args,ids)
        self.assertFalse((first/"efficiency.json").exists())
        self.assertFalse((first/"cohort.json").exists())
