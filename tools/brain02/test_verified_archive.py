"""HQ-LINK-12. Local synthetic ledgers only."""
import copy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest

from audit_ledger import audit
from fixture_archive import ingest, ingest_verified
from mono_gate import canonical
from test_archive_gate import Base, files, pack_of, sign


class VerifiedArchive(Base):
    def checked(self, package):
        return ingest_verified(package, self.src, self.path)

    def test_cli_distinguishes_structural_and_snapshot_check(self):
        export = self.src.parent / "sample.json"
        export.write_text(canonical(self.pack), encoding="utf8")
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("fixture_archive.py")),
               str(export), str(self.path)]
        first = json.loads(subprocess.check_output(cmd))
        again = json.loads(subprocess.check_output(cmd + ["--source", str(self.src)]))
        self.assertEqual((first["source_checked"], first["new"]), (False, 2))
        self.assertEqual((again["source_checked"], again["duplicate"]), (True, 2))
        self.assertEqual(again["market_training_imported"], 0)
        self.assertEqual(self.pack, audit(self.src))

    def test_coherent_changes_require_trusted_source(self):
        for field, change in [
            ("price", lambda r: r["observations"][0]["tick"].update(price=999)),
            ("clock", lambda r: r.update(decision_mono=90)),
            ("card", lambda r: r["fields"].update(reason="other")),
        ]:
            with self.subTest(field=field):
                p = copy.deepcopy(self.pack)
                change(p["records"][0])
                structural = ingest(sign(p), self.dir / (field + ".sqlite"))
                self.assertFalse(structural["source_checked"])
                with self.assertRaisesRegex(ValueError, "differs"):
                    self.checked(p)
                self.assertFalse(self.path.exists())

    def test_missing_decision_or_changed_rejection_total(self):
        self.assertEqual(self.checked(self.pack)["new"], 2)
        before = files(self.dir)
        p = copy.deepcopy(self.pack)
        p["summary"]["rejected_attempts"] += 1
        for sample in (sign(p), pack_of(p["records"][:1]), pack_of([])):
            with self.assertRaisesRegex(ValueError, "differs"):
                self.checked(sample)
            self.assertEqual(files(self.dir), before)

    def test_quarantine_blocks_even_matching_valid_subset(self):
        with self.l.db:
            self.l.db.execute("UPDATE decisions SET result='{}' WHERE id='p'")
        with self.assertRaisesRegex(ValueError, "quarantined"):
            self.checked(pack_of(self.pack["records"][:1]))
        self.assertFalse(self.path.exists())

    def test_stale_batch_then_new_snapshot_and_repeat(self):
        from test_mono_gate import B, O
        self.l.decide("later", None, B, O, 100, 0, local_id="other", transport="pending")
        with self.assertRaisesRegex(ValueError, "differs"):
            self.checked(self.pack)
        self.assertFalse(self.path.exists())
        current = audit(self.src)
        self.assertEqual(self.checked(current)["new"], 3)
        self.assertEqual(self.checked(current)["duplicate"], 3)
        self.assertEqual(len(self.rows()), 3)

    def test_source_and_sidecar_paths_are_protected(self):
        before = files(self.src.parent)
        for dest in (self.src, Path(str(self.src) + "-journal"), Path(str(self.src) + "-wal")):
            with self.assertRaises(ValueError):
                ingest_verified(self.pack, self.src, dest)
        self.assertEqual(files(self.src.parent), before)

    def test_archive_symlink_is_not_followed(self):
        target = self.dir / "other.db"
        self.path.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.checked(self.pack)
        self.assertFalse(target.exists())

    def test_unexpected_schema_object_blocks_even_repeat(self):
        self.checked(self.pack)
        with sqlite3.connect(self.path) as db:
            db.execute("CREATE TRIGGER sqliteXerase AFTER INSERT ON fixture_exports "
                       "BEGIN DELETE FROM fixture_decisions; END")
        before = files(self.dir)
        p = copy.deepcopy(self.pack)
        p["summary"]["rejected_attempts"] += 1
        with self.assertRaisesRegex(ValueError, "dedicated"):
            ingest(sign(p), self.path)
        self.assertEqual(files(self.dir), before)
        self.assertEqual(len(self.rows()), 2)

    def test_counts_do_not_coerce_bool_or_float(self):
        for value in (True, 1.0):
            p = copy.deepcopy(self.pack)
            p["summary"]["coverage"]["partial"] = value
            with self.assertRaisesRegex(ValueError, "coverage count"):
                ingest(sign(p), self.path)
        self.assertFalse(self.path.exists())

    def test_overflow_range_requires_integer_bounds(self):
        row = copy.deepcopy(self.pack["records"][0])
        row.update(through=501, observations=[], coverage="partial",
                   flags=["window_overflow"], untracked={"from":501, "to":501},
                   missing=[{"seq":i,"reason":"missing"} for i in range(1,501)])
        self.assertEqual(ingest(pack_of([row]), self.path)["new"], 1)
        row["untracked"]["from"] = 501.0
        with self.assertRaisesRegex(ValueError, "untracked numbers"):
            ingest(pack_of([row]), self.path)


if __name__ == "__main__":
    unittest.main()
