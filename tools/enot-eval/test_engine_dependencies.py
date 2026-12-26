"""Synthetic controls for dependency drift. Never edit the working tree."""
from contextlib import contextmanager
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import linked
import trial
from test_cohort import start, price
from test_linked import prepare
from test_trial import T

DEPS = ("memory.py", "costs.py")


@contextmanager
def drift(name):
    read = Path.read_bytes
    target = Path(trial.__file__).resolve().with_name(name)

    def changed(path):
        raw = read(path)
        return raw + b"\n# synthetic revision\n" if path == target else raw

    with patch.object(Path, "read_bytes", changed):
        yield


class Dependencies(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_loaded_code_cannot_create_or_freeze_after_drift(self):
        ref = prepare(self.root, "before", T)
        for i, name in enumerate(DEPS):
            with self.subTest(name=name), drift(name):
                with self.assertRaisesRegex(ValueError, "Version changed"):
                    prepare(self.root, str(i), T)
                with self.assertRaisesRegex(ValueError, "Version changed"):
                    linked.freeze([ref])
                self.assertFalse((ref[0]/"cohort.json").exists())
                self.assertFalse((self.root/str(i)/"plan.json").exists())

    def test_after_freeze_before_first_and_second_disclosure(self):
        refs, frozen = start(self.root)
        receipts = []
        for i in range(2):
            loader = Mock(return_value=price(i))
            for name in DEPS:
                with self.subTest(name=name, step=i), drift(name):
                    with self.assertRaisesRegex(ValueError, "Version changed"):
                        linked.release_next(refs, frozen, receipts, loader)
                    loader.assert_not_called()
                    for file in ("brain.jsonl","outcome.started","outcome.json"):
                        self.assertFalse((refs[i][0]/file).exists())
            receipts.append(linked.release_next(refs, frozen, receipts, loader))
            loader.assert_called_once_with()
        before = linked.evaluate(refs, frozen, receipts)
        for name in DEPS:
            with drift(name), self.assertRaisesRegex(ValueError, "Version changed"):
                linked.evaluate(refs, frozen, receipts)
        self.assertEqual(linked.evaluate(refs, frozen, receipts), before)

    def test_restart_uses_original_plan_pin(self):
        refs, frozen = start(self.root)
        tools = Path(trial.__file__).resolve().parents[1]
        isolated = self.root/"copy"
        for name in ("enot-eval", "brain02"):
            (isolated/name).mkdir(parents=True)
            for path in (tools/name).glob("*.py"):
                if not path.name.startswith("test_"):
                    copyfile(path, isolated/name/path.name)
        program = """import sys,json
from pathlib import Path
sys.path.insert(0,".")
import linked
refs = [(Path(f),p) for f,p in json.loads(sys.argv[1])]
def unexpected():
    raise AssertionError("outcome accessed")
try:
    linked.release_next(refs,sys.argv[2],[],unexpected)
except ValueError as exc:
    print(exc)
"""
        for name in DEPS:
            path = isolated/"enot-eval"/name
            raw = path.read_bytes()
            path.write_bytes(raw + b"\n# harmless revision\n")
            result = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", program, json.dumps(refs, default=str), frozen],
                cwd=path.parent, text=True)
            self.assertEqual(result.strip(), "Version changed")
            self.assertFalse((refs[0][0]/"outcome.started").exists())
            path.write_bytes(raw)
        self.assertTrue(linked.release_next(refs, frozen, [], lambda: price(0)))

    def test_line_endings_match_existing_trial_policy(self):
        old = Path.read_bytes
        paths = {Path(trial.__file__).resolve().with_name(n) for n in DEPS}
        def windows(path):
            raw = old(path)
            return raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n") if path in paths else raw
        engine = trial._engine()
        with patch.object(Path, "read_bytes", windows):
            self.assertEqual(trial._engine(), engine)
