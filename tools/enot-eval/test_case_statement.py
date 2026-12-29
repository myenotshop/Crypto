"""End-to-end checks for historical costs and the limits of a partial replay."""
import json
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import case_screen as case
import case_statement as statement
from memory import as_bytes
from test_decision_witness import lost
from test_roster_recovery import contents


class History(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.p = self.home/"seed"
        self.pin = case.prepare(self.p)
        self.token = statement.register(self.p, self.pin)
        self.before = statement.decisions(self.p, self.pin, self.token)
        self.base = contents(self.p)
        self.addCleanup(self.assert_unchanged)

    def assert_unchanged(self):
        self.assertEqual(contents(self.p), self.base)

    def example(self, name, permission="normal", mode="demo"):
        root = self.home/name
        if permission == "normal":
            copytree(self.p, root)
            pin, token = self.pin, self.token
        else:
            pin = case.prepare(root, permission)
            token = statement.register(root, pin)
        disclosure = case.reveal(root, pin, mode)
        with patch.object(case, "_world", side_effect=AssertionError), \
             patch.object(case.trial, "run", side_effect=AssertionError):
            args = root, pin, token, disclosure
            return *args, statement.record(*args)

    def test_future_independence_and_cost_boundaries(self):
        self.assertEqual(self.before["answers"]["local"][case.A]["trigger"]["level"], 60)
        self.assertEqual(self.before["routing"][case.C], "rejected")
        self.assertNotIn("net", self.before)
        fixtures = [
            ("normal","demo", "closed",107,0,2,6,9),
            ("normal","reverse", "closed",92,0,2,-9,104-92),
            ("normal","gap", "missing_exit",40,60,1,None,None),
            ("normal","mid-gap", "closed",107,0,2,6,None),
            ("normal","gap-b", "closed",107,0,2,6,9),
            ("normal","gap-both", "missing_exit",40,60,1,None,None),
            ("held","demo", "withheld",40,60,1,None,None),
            ("held-b","demo", "closed",107,0,2,6,9),
            ("unconfirmed","demo", "entry_only",40,60,1,None,None),
            ("late-entry","demo", "closed",94,0,2,-7,9)]
        for permission, mode, *want in fixtures:
            with self.subTest(permission=permission, mode=mode):
                args = self.example(permission+mode, permission, mode)
                files = contents(args[0])
                result = statement.read(*args)
                self.assertEqual(result["scope"], "replayed")
                self.assertEqual(result["decisions"], self.before)
                values = result["historical_accounts"]
                a = values["local"]
                fields = ["state","last_confirmed_cash","locked_at_last_event","fees_confirmed","net"]
                self.assertEqual([a[k] for k in fields]+[a["drawdown"] and a["drawdown"]["exact"]],want)
                self.assertEqual(values["B"]["fees_confirmed"],0)
                self.assertEqual(values["B"]["state"],"pass")
                if mode=="reverse":
                    # Equity peaks at 40+64 and closes at 40+53-1 after the exit fee.
                    data = case.view(args[0], args[1], args[3])[1]
                    curve = data["single_case"]["values"]["local"]["valuation"]["nodes"]
                    self.assertEqual([node["equity"] for node in curve],
                                     [100,94,92,96,103,104,92,92])
                if mode=="mid-gap":
                    self.assertEqual(a["drawdown"],dict(lower=7,upper=None,exact=None))
                if permission=="late-entry":
                    self.assertEqual(a["denied"], [[case.SID, case.A]])
                if permission=="normal":
                    self.assertEqual(a["ledger"][1]["reason"], "capital")
                    self.assertEqual(a["ledger"][1]["fee"],0)
                self.assertEqual(contents(args[0]), files)

    def test_loss_after_disclosure_vs_absence_of_record(self):
        args = self.example("one")
        root = args[0]
        original = contents(root)
        known = statement.read(*args)["historical_accounts"]
        for name in statement._names():
            with self.subTest(name=name), lost(root/name):
                with self.assertRaises(FileNotFoundError):
                    statement.record(*args[:-1])
                if name in ("frozen","listings"):
                    with self.assertRaises(FileNotFoundError):
                        statement.read(*args)
                    continue
                with patch.object(case, "view", side_effect=AssertionError):
                    saved = statement.read(*args)
                self.assertEqual(saved["scope"],"archived_only")
                self.assertEqual(saved["missing"],[name])
                self.assertEqual(saved["historical_accounts"], known)
                if name == "trial/local.json":
                    self.assertNotIn("local",saved["decisions"]["answers"])
                    self.assertIn("A",saved["decisions"]["answers"])
        self.assertEqual(contents(root), original)

    def test_disclosure_fork_tamper_and_equal_totals(self):
        demo = self.example("demo")
        reverse = self.example("reverse", mode="reverse")
        self.assertNotEqual(demo[3], reverse[3])
        with self.assertRaisesRegex(ValueError,"Wrong statement binding"):
            statement.read(*demo[:-1], reverse[-1])
        root = demo[0]
        with self.assertRaisesRegex(ValueError,"Disclosure already started"):
            statement.register(*demo[:2])
        raw, stamp = demo[-1]
        changed = json.loads(raw)
        rows = changed["accounts"]["local"]["ledger"]
        rows[0]["fee"], rows[1]["fee"] = 0,1
        with lost(root/"trial/B.json"):
            with self.assertRaisesRegex(ValueError, "Changed statement"):
                statement.read(*demo[:-1], (as_bytes(changed),stamp))
            (root/"trial/outcome.json").write_bytes((reverse[0]/"trial/outcome.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "Changed historical evidence"):
                statement.read(*demo)

    def test_new_interpreter_reopens_original_explanation(self):
        args = self.example("restart")
        root, pin, (dec, key), rc, (archive, stamp) = args
        for name, data in (("decision",dec), ("archive",archive)):
            (self.home/name).write_bytes(data)
        child = """import sys
sys.path.insert(0,'.')
from pathlib import Path
import case_statement as s
from memory import as_bytes
home=Path(sys.argv[1])
p,k,r,t=sys.argv[2:]
result=s.read(home/'restart',p,((home/'decision').read_bytes(),k),r,((home/'archive').read_bytes(),t))
sys.stdout.buffer.write(as_bytes(result))"""
        command = [sys.executable,"-I","-B","-c",child,str(self.home),pin,key,rc,stamp]
        for files in ([], [root/"trial/A.receipt"], [root/"minute", root/"trial/outcome.json"]):
            with lost(*files):
                previous = contents(self.home)
                out = subprocess.check_output(command,cwd=Path(__file__).parent)
                self.assertEqual(out,as_bytes(statement.read(*args)))
                self.assertEqual(previous, contents(self.home))
