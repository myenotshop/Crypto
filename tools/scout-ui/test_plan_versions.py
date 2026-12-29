"""Render synthetic historical variants with today's renderer, not historical binaries.

The test double only captures bytes in setup. Every read under test uses the
unmodified renderer, file verifier and independently checked registration.
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import plan_history as ph

app = ph.app


def stage_version(stage, anchor, pin, version):
    journal, screen = stage / "journal", stage / "screen"
    path = screen / "receipts.json"
    path.write_text(json.dumps({"version": version}), encoding="utf-8")
    with patch.object(app.case_export, "check") as capture:
        app._desktop_export(journal, pin, None, check=screen)
        capture.assert_called_once()
        files = capture.call_args.args[1]
    for name, data in files.items():
        (screen / name).write_bytes(data)
    record = json.loads(anchor.read_bytes())
    record[2] = app.inventory(stage)
    anchor.write_bytes(app.as_bytes(record))


class Versions(unittest.TestCase):
    def test_formats(self):
        with tempfile.TemporaryDirectory() as d:
            source = app.Episodes(Path(d).resolve() / "source")
            copy = app.Episodes(source.home.parent / "copy")
            episode = source.new()
            original = ph.read_plan(source.home, episode)
            shutil.copytree(source.home, copy.home)
            folder, anchors = copy.paths(episode)
            stage, anchor = folder / "plan", anchors / "plan"
            seen = {}
            for version in range(1, 40):
                if version == 3:  # reserved for an outcome with a missing price
                    continue
                with self.subTest(version=version):
                    stage_version(stage, anchor, original.pin, version)
                    stamp = app.inventory(copy.home)
                    candidate = ph.read_plan(copy.home, episode)
                    self.assertEqual(candidate.version, version)
                    self.assertEqual(candidate.reasons, original.reasons)
                    self.assertEqual(candidate.pin, original.pin)
                    self.assertEqual(app.inventory(copy.home), stamp)
                    status, text = ph.describe(original, candidate)
                    self.assertEqual(status, 0)
                    for ext, index in (("HTML", 0), ("SVG", 1)):
                        page = "before." + ext.lower()
                        a = (source.paths(episode)[0] / "plan/screen" / page).read_bytes()
                        b = (stage / "screen" / page).read_bytes()
                        self.assertEqual(a == b, original.pages[index] == candidate.pages[index])
                        word = "совпадает" if a == b else "различается"
                        self.assertIn(f"{ext} плана {word}.", text)
                    seen.setdefault(candidate.pages, []).append(version)
            self.assertEqual(sum(map(len, seen.values())), 38)
            self.assertEqual(ph.read_plan(source.home, episode), original)
            print("Synthetic page groups:", list(seen.values()))

    def test_invalid_versions(self):
        with tempfile.TemporaryDirectory() as d:
            store = app.Episodes(Path(d).resolve())
            episode = store.new()
            folder, anchors = store.paths(episode)
            stage, anchor = folder / "plan", anchors / "plan"
            manifest = stage / "screen/receipts.json"
            base = json.loads(manifest.read_bytes())
            for version in (3, 0, 40, 39.0, True, None, "39", [], {}):
                with self.subTest(version=version):
                    base["version"] = version
                    manifest.write_bytes((json.dumps(base, sort_keys=True, indent=2) + "\n").encode())
                    record = json.loads(anchor.read_bytes())
                    record[2] = app.inventory(stage)
                    anchor.write_bytes(app.as_bytes(record))
                    status, message = ph.inspect(episode, store.home)
                    self.assertEqual(status, 2)
                    self.assertNotIn("TEST-A", message)

    def test_local_refusals_across_help_change(self):
        initial = app.case._policy
        for refused in ((app.case.A,), (app.case.B,), (app.case.A, app.case.B)):
            def policy(role, candidates, values):
                answers = initial(role, candidates, values)
                if role == "local":
                    for symbol in refused:
                        answers[symbol] = app.case.decision("pass", app.case.D, 60, "Открытый пример отказа")
                return answers
            with self.subTest(refused=refused), tempfile.TemporaryDirectory() as d:
                store = app.Episodes(Path(d).resolve())
                with patch.object(app.case, "_policy", policy):
                    name = store.new()
                current = ph.read_plan(store.home, name)
                folder, anchors = store.paths(name)
                stage = folder / "plan"
                stage_version(stage, anchors / "plan", current.pin, 25)
                earlier = ph.read_plan(store.home, name)
                self.assertNotEqual(current.pages, earlier.pages)
                self.assertEqual(current.reasons, earlier.reasons)
                status, text = ph.describe(earlier, current)
                self.assertEqual(status, 0)
                self.assertNotIn("Енот · выше OI", text)
                self.assertEqual(text.count("Открытый пример отказа"), len(refused))
                if len(refused) == 1:
                    self.assertIn("расходятся с планом", text)
                else:
                    self.assertIn("отказался от обоих", text)
