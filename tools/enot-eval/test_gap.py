"""Regressions for ACK 167. All inputs are invented."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from test_trial import A, D, T, SNAP, ROLES, choice, fx, future, quote
import trial


class Audit(TestCase):
    def prepare(self, field="price", at=D, recorded=D, required=True, newer=False):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        rows = fx.market("sample", T)
        old = quote(age=900)
        clock = [T]
        db = trial.j.Journal(":memory:", clock=lambda:clock[0])
        try:
            for row in rows:
                db.add(row)
            if field:
                card = fx.card("sample", A, T, confirmation=old)
                db.add(card)
                clock[0] = recorded
                db.add(fx.base("sample","recheck","ref",at,card=card["id"],
                               input=field,verdict="gap",evidence_ref="synthetic"))
            head = db.export(root/"source")
        finally:
            db.close()
        dest = root/"run"
        pin = trial.start(dest,root/"source",head,SNAP,D,dict.fromkeys(ROLES,"v"),
                          [old,quote()] if newer else [old],needs=("oi",) if required else ())
        return dest,pin

    def scenario(self, blocked, **kwargs):
        folder,pin = self.prepare(**kwargs)
        fn = Mock(return_value=choice("pass"))
        for role in ROLES:
            trial.run(folder,pin,role,fn)
        self.assertEqual(fn.call_count, 0 if blocked else 3)
        result = trial.release(folder,pin,future)
        self.assertEqual(trial.release(folder,pin,None,expected_receipt=result["receipt"]),result)
        log = trial.j.load(folder/"brain.jsonl",result["head"])
        cards = [r for r in log if r["kind"]=="card" and r["symbol"]==A]
        self.assertEqual(len(cards),3)
        for c in cards:
            view = trial.card_view(c,log)
            self.assertEqual((view["usable_then"],view["usable_now"]),(not blocked,not blocked))
            self.assertEqual("revoked_at_decision" in view["blocked"],blocked)
        self.assertEqual([r["status"] for r in result["cards"] if r["symbol"]==A],
                         ["insufficient" if blocked else "pass"]*3)
        return log, result

    def test_all_roles_and_fields(self):
        for name in ("price","oi","confirmation"):
            for at in (T,D,D+1):
                with self.subTest(name=name,at=at):
                    log,result = self.scenario(at<=D,field=name,at=at)
                    gaps = [r for r in log if r["kind"]=="recheck"]
                    self.assertEqual(len(gaps),3 if at<=D else 0)
                    if name=="confirmation" and gaps:
                        self.assertIsNone(result["cards"][0]["confirmation"])
                        self.assertEqual(trial.card_view(log[2],log)["confirmation"]["state"],"revoked")

    def test_late_recording(self):
        self.scenario(False,at=T,recorded=D+1)

    def test_other_quote_and_optional_oi(self):
        self.scenario(False,field="confirmation",newer=True)
        self.scenario(False,field="oi",required=False)

    def test_interrupted(self):
        f,p = self.prepare(field=None)
        fn = Mock(side_effect=SystemExit)
        with self.assertRaises(SystemExit):
            trial.run(f,p,"local",fn)
        with self.assertRaisesRegex(ValueError,"unfinished"):
            trial.run(f,p,"local",fn)
        fn.assert_called_once()
        trial.run(f,p,"local",None)
        saved = json.loads((f/"local.json").read_bytes())["body"]
        self.assertTrue(saved["interrupted"])
        self.assertEqual(saved["cards"][0]["status"],"unavailable")

    def test_invalid_response_saved_and_deletion_detected(self):
        f,p = self.prepare(field=None)
        bad = {A:dict(action="idea",reason="incomplete")}
        trial.run(f,p,"local",lambda _:bad)
        path = f/"local.json"
        body = json.loads(path.read_bytes())["body"]
        self.assertEqual(json.loads(body["response_json"]),bad)
        self.assertEqual(body["cards"][0]["status"],"invalid")
        path.unlink()
        with self.assertRaisesRegex(ValueError,"Incomplete participant"):
            trial.run(f,p,"local",None)
