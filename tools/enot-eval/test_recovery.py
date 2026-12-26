"""Failure and counterfactual tests on the same synthetic journal."""
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import trial
from test_trial import A, D, SNAP, T, choice, fx, future, idea, quote


class Recovery(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def start(self, name="trial", price=100.1, age=1000, needs=()):
        roster, snap = fx.market("sample", T)
        snap["candidates"][0]["inputs"]["oi"] = fx.obs(500.0, D-age)
        db = trial.j.Journal(":memory:", clock=lambda:T)
        path = self.root/(name+".jsonl")
        try:
            for x in (roster, snap):
                db.add(x)
            head = db.export(path)
        finally:
            db.close()
        folder = self.root/name
        pin = trial.start(folder, path, head, SNAP, D, {"local":"v1"},
                          [quote(value=price)], needs=needs)
        return folder, pin

    def test_required_oi(self):
        for name, age, required, status in (("ok",15000,True,"pass"),
                                            ("stale",15001,True,"insufficient"),
                                            ("optional",15001,False,"pass")):
            folder,pin = self.start(name, age=age, needs=iter(["oi"] if required else []))
            fn = Mock(return_value=choice("pass"))
            trial.run(folder,pin,"local",fn)
            item = trial.release(folder,pin,future)["cards"][0]
            self.assertEqual(item["status"],status)
            self.assertEqual(fn.call_count,int(status=="pass"))
            self.assertEqual(item["needs"],["oi"] if required else [])

    def test_no_idea_after_cancel_or_target(self):
        for price in (98,99,104,105):
            folder,pin = self.start(str(price),price=price)
            trial.run(folder,pin,"local",lambda _:idea())
            self.assertEqual(trial.release(folder,pin,future)["cards"][0]["status"],"invalid")

    def test_failed_write_does_not_leave_partial_role(self):
        folder,pin = self.start()
        with patch("trial.os.link",side_effect=OSError("synthetic write error")), self.assertRaises(OSError):
            trial.run(folder,pin,"local",lambda _:idea())
        self.assertFalse((folder/"local.json").exists())
        self.assertEqual(trial.progress(folder,pin)["done"],0)
        with self.assertRaises(ValueError):
            trial.release(folder,pin,future)
        trial.run(folder,pin,"local",lambda _:idea())
        self.assertEqual(trial.release(folder,pin,future)["cards"][0]["status"],"idea")

    def test_restart_between_export_and_seal(self):
        folder,pin = self.start()
        trial.run(folder,pin,"local",lambda _:idea())
        saved = (folder/"local.json").read_bytes()
        reader = Mock(side_effect=future)
        real = trial.persist
        def fail(path, data):
            if path.name == "seal.json":
                raise OSError("interrupted")
            real(path,data)
        with patch.object(trial,"persist",fail), self.assertRaises(OSError):
            trial.release(folder,pin,reader)
        reader.assert_not_called()
        self.assertTrue((folder/"brain.jsonl").exists())
        code = ("from test_trial import future; import trial,sys; from pathlib import Path; "
                "r=trial.release(Path(sys.argv[1]),sys.argv[2],future); import json; print(json.dumps(r['receipt']))")
        saved_receipt = run([sys.executable,"-B","-c",code,str(folder),pin], cwd=Path(__file__).parent,
                   check=True,capture_output=True,text=True).stdout.strip()
        result = trial.release(folder,pin,reader,expected_receipt=json.loads(saved_receipt))
        reader.assert_not_called()
        self.assertEqual(result["cards"][0]["status"],"idea")
        self.assertEqual((folder/"local.json").read_bytes(),saved)

    def test_after_loader_failure_no_revote(self):
        folder,pin = self.start()
        trial.run(folder,pin,"local",lambda _:idea())
        with self.assertRaises(OSError):
            trial.release(folder,pin,Mock(side_effect=OSError("offline")))
        with self.assertRaises(ValueError):
            trial.run(folder,pin,"local",lambda _:choice("pass"))
        reader = Mock(side_effect=future)
        with self.assertRaisesRegex(ValueError, "Unacknowledged"):
            trial.release(folder,pin,reader)
        reader.assert_not_called()

    def test_legacy_packet_cannot_skip_decision_time(self):
        snap = fx.market("sample",T)[1]
        with self.assertRaisesRegex(ValueError,"explicit decision"):
            trial.packet(snap,A,("price",))

    def test_changed_future_does_not_change_answers(self):
        cases=[]
        for label, price in (("lower",70),("higher",130)):
            folder,pin = self.start(label)
            trial.run(folder,pin,"local",lambda _:idea())
            def load():
                result=future()
                result["prices"][A]=price
                return result
            cases.append(trial.release(folder,pin,load))
        x,y = cases
        self.assertNotEqual(x["future"],y["future"])
        self.assertEqual(x["cards"],y["cards"])
        self.assertEqual(x["head"],y["head"])
