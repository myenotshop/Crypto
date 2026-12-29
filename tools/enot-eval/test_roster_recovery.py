"""Read-only recovery checks on disposable open fixtures. No external inputs."""
import json
from pathlib import Path
from shutil import copyfile, copytree
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import case_screen as case
import listing_radar as listings
from memory import as_bytes
import test_verified_radar as fixtures


def contents(root):
    return {f.relative_to(root): f.read_bytes() for f in root.rglob("*") if f.is_file()}


class GroupRecovery(TestCase):
    def test_missing_group_marker_before_first_disclosure(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            key, scans, assignments = fixtures.prepare(root)
            args = fixtures.PLAN, key, scans
            case.radar.freeze(*args, assignments)
            original = contents(root)
            status = [r["status"] for r in case.radar.inspect(*args)]
            self.assertEqual(status, ["decided", "empty", "decided"])
            marker = root / "trial-2" / "cohort.json"
            marker.unlink()
            previous = contents(root)
            with self.assertRaisesRegex(ValueError, "Decision set changed"):
                case.radar.inspect(*args)
            self.assertEqual(contents(root), previous)
            marker.write_bytes(original[marker.relative_to(root)])
            self.assertEqual([r["status"] for r in case.radar.inspect(*args)], status)
            self.assertEqual(contents(root), original)


class Recovery(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "original"
        self.pin = case.prepare(self.source)
        self.original = contents(self.source)
        self.addCleanup(self.assert_unchanged)

    def assert_unchanged(self):
        self.assertEqual(contents(self.source), self.original)

    def clone(self, name, *, disclose=True):
        folder = copytree(self.source, self.root / name)
        rc = case.reveal(folder, self.pin, "demo") if disclose else None
        args = case._restore(folder, self.pin)[0]
        return folder, rc, args

    def all_pass(self):
        # Independent valid trial for the very same packet. Only the radar
        # admits this alternative policy. The screen mandates a leader.
        folder = self.root / "all_pass"
        policy = case._policy
        with patch.object(case, "_policy", lambda _, xs, scores: policy("B", xs, scores)):
            case.prepare(folder)
        registration, head, key, listing, prefix, *_ = json.loads((folder/"frozen").read_bytes())
        self.assertEqual((folder/"trial/plan.json").read_bytes(),
                         (self.source/"trial/plan.json").read_bytes())
        evidence = listings.Evidence(folder/"listings", listing, {case.SID: prefix})
        scan = case.radar.Scan(folder/"source", head, (folder/"trial", key), folder/"minute")
        report = listings.diagnose(case.PLAN, registration, evidence, {case.SID: scan})
        self.assertEqual(report["status"], "covered")
        self.assertEqual(report["counts"]["slots"]["no_signal"], 1)
        self.assertEqual(report["counts"]["pairs"]["planned"], 3)
        return folder

    def test_mixed_responses_before_and_after_disclosure(self):
        alt = self.all_pass()
        for disclose in (False, True):
            with self.subTest(disclose=disclose):
                p, rc, args = self.clone(str(disclose), disclose=disclose)
                self.assertEqual(listings.diagnose(*args[:4])["counts"]["slots"]["decided"], 1)
                for role in ("local", "A"):
                    for ext in ("json", "receipt"):
                        f = Path("trial") / (role + "." + ext)
                        copyfile(alt/f, p/f)
                previous = contents(p)
                with self.assertRaises(ValueError):
                    case.view(p, self.pin, rc)
                with self.assertRaises(ValueError):
                    listings.diagnose(*args[:4])
                self.assertEqual(contents(p), previous)

    def test_missing_inputs_keep_denominator_and_no_invented_passes(self):
        cases = [(["source"], "missing"), (["minute"], "filter_blocked"),
                 (["trial/B.json", "trial/B.receipt"], "missing_decisions")]
        for files, expected in cases:
            with self.subTest(status=expected):
                p, rc, args = self.clone(expected)
                for file in files:
                    (p/file).unlink()
                previous = contents(p)
                report = listings.diagnose(*args[:4])
                self.assertEqual((report["status"], report["actual_pairs"]), ("partial", 3))
                self.assertEqual({c["status"] for c in report["checks"]}, {expected})
                self.assertEqual(report["counts"]["slots"]["no_signal"], 0)
                if expected == "missing_decisions":
                    self.assertEqual(report["counts"]["roles"]["B"]["unresolved"], 2)
                else:
                    self.assertTrue(all(c["confirmed"] is None for c in report["checks"]))
                with self.assertRaises(ValueError):
                    case.view(p, self.pin, rc)
                self.assertEqual(contents(p), previous)

    def test_lost_seal_after_disclosure(self):
        p, _, args = self.clone("lost")
        (p/"trial/seal.json").unlink()
        previous = contents(p)
        with self.assertRaises(ValueError):
            listings.diagnose(*args[:4])
        self.assertEqual(contents(p), previous)

    def test_costs_and_capital_skip_on_reopen(self):
        p, rc, args = self.clone("costs")
        before = contents(p)
        original = case.view(self.source, self.pin)[0]
        with patch.object(case, "_world", side_effect=AssertionError), \
             patch.object(case.trial, "run", side_effect=AssertionError):
            front, report = case.view(p, self.pin, rc)
            self.assertEqual(as_bytes(front), as_bytes(original))
            self.assertEqual(as_bytes(case.view(p, self.pin, rc)), as_bytes([front, report]))
            account = report["single_case"]["values"]["local"]
            ledger = account["ledger"]
            self.assertEqual([(r["action"], r["before"], r["after"], r["fee"]) for r in ledger],
                             [("enter",101,40,1), ("skip",40,40,0), ("exit",40,107,1)])
            self.assertEqual(ledger[1]["reason"], "capital")
            self.assertEqual((account["fees"], account["net"]), (2, 68-60-2))
            self.assertIn("Свободно 107 · комиссии 2", case.render(p, self.pin, rc))
            outcomes = [json.loads((p/"released").read_bytes())[1]]
            saved = listings.compare(*args, outcomes)
            listings.verify_report(*args, outcomes, as_bytes(saved))
            # Keep net, ending cash and total fees identical while moving
            # the entry fee to the skipped order. Totals cannot catch it.
            rows = saved["shared"][0]["accounts"][0]["ledger"]
            rows[0]["fee"], rows[1]["fee"] = 0, 1
            with self.assertRaisesRegex(ValueError, "Saved listing report changed"):
                listings.verify_report(*args, outcomes, as_bytes(saved))
        self.assertEqual(contents(p), before)
