"""Synthetic pair and detached copy, no desktop or private files."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

from media import IntakeError, fingerprint
from own import Cancelled, Dialogs
from pilot import fixture
from reopen import reopen
from review import build, manifest
from verify import verify, verify_single


class LateTSV(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        home = Path(tmp.name)
        cls.movie = fixture(home, "reference.mp4")
        cls.text = home/"test.tsv"
        cls.raw = "1\t0:00\tНе спеши\n2\t0:01\tЖди\n3\t0:01\tЕщё\n4\t0:02\tВсё\n".encode()
        cls.text.write_bytes(cls.raw)
        cls.full = fingerprint(cls.text)
        cls.lost = cls.raw.replace("Не ".encode(), b"")
        cls.text.write_bytes(cls.lost)
        cls.actual = fingerprint(cls.text)
        cls.ready = build(cls.movie, home, captions=cls.text, clock="video")
        cls.single = home/"single"
        shutil.copytree(cls.ready/"A", cls.single/"A")
        shutil.copyfile(cls.ready/"receipt.json", cls.single/"receipt.json")
        cls.text.unlink()
        cls.roots = (cls.ready, cls.single)

    def attempt(self, root, answers, expected, external=False, stamp=None):
        ui, launch = Mock(), Mock()
        receipt = root/"receipt.json"
        ui.file.side_effect = [receipt, self.movie, self.text]
        ui.stamp.return_value = stamp or fingerprint(receipt)
        ui.confirm.return_value = True
        ui.choice.side_effect = ["B", "pin", "external" if external else "internal"]
        ui.simple.askstring.side_effect = answers
        ui.reference.side_effect = lambda kind: Dialogs.reference(ui, kind)
        if isinstance(expected, str):
            side = "A" if root == self.single else "B"
            page = reopen(ui, launch)
            self.assertEqual(page, root/side/"index.html")
            launch.assert_called_once_with(str(page))
            message = ui.info.call_args.args[0]
            self.assertIn(expected, message)
            self.assertIn("Полнота речи", message)
        else:
            with self.assertRaises(expected):
                reopen(ui, launch)
            launch.assert_not_called()
        return ui

    def test_late(self):
        def snapshot():
            return {p: fingerprint(p) for root in self.roots for p in root.rglob("*") if p.is_file()}
        before = snapshot()
        for root in self.roots:
            for answers, result in [
                ([self.full, "4"], IntakeError), ([self.actual, "3"], IntakeError),
                (["", "5"], IntakeError), ([None], Cancelled), ([self.actual, None], Cancelled),
                (["", ""], "Полнота TSV не подтверждена"),
                (["", "4"], "Текст не проверен"),
                ([" "+self.actual.upper()+" ", "4"], "Байты TSV совпали"),
                (["bad", self.actual, "0", "4"], "строк TSV"),
            ]:
                with self.subTest(root=root.name, result=result, answers=answers):
                    ui = self.attempt(root, answers, result)
                    ui.reference.assert_called_once_with("TSV")
        self.assertEqual(before, snapshot())

    def test_external(self):
        self.addCleanup(self.text.unlink, missing_ok=True)
        self.text.write_bytes(self.lost)
        self.attempt(self.ready, [self.actual, "4"], "Сверено с TSV вне папки пары", True)
        self.attempt(self.ready, [self.full, "4"], IntakeError, True)
        self.text.write_bytes(self.raw)
        self.attempt(self.ready, [self.actual, "4"], IntakeError, True)

    def test_receipt(self):
        self.attempt(self.single, [], IntakeError, stamp="0"*64).reference.assert_not_called()
        for root in self.roots:
            receipt = root/"receipt.json"
            data = receipt.read_bytes()
            def replace(*args, **kwargs):
                receipt.write_bytes(data + b" ")
                return ""
            try:
                self.attempt(root, replace, IntakeError).reference.assert_called_once_with("TSV")
            finally:
                receipt.write_bytes(data)

    def test_bytes(self):
        pin = fingerprint(self.single/"receipt.json")
        for other in (b"\xef\xbb\xbf"+self.lost, self.lost.replace(b"\n", b"\r\n"),
                      self.lost.replace(b"0:02", b"0:01"), self.lost.replace("Ещё".encode(), "Жди".encode())):
            digest = hashlib.sha256(other).hexdigest()
            with self.assertRaisesRegex(IntakeError, "контрольная сумма"):
                verify_single(self.single, pin, tsv_sha256=digest)
            with self.assertRaisesRegex(IntakeError, "контрольная сумма"):
                verify(self.ready, self.movie, tsv_sha256=digest)

    def test_legacy_and_saved(self):
        self.addCleanup(self.text.unlink, missing_ok=True)
        self.text.write_bytes(self.lost)
        root = build(self.movie, self.movie.parent, captions=self.text, clock="video",
                     tsv_sha256=self.actual, tsv_count=4)
        for legacy in (False, True):
            if legacy:
                # Simulate a package predating the optional TSV metadata.
                receipt = root/"receipt.json"
                info = json.loads(receipt.read_bytes())
                del info["tsv"]
                for side in ("A", "B"):
                    report = root/side/"speech/result.json"
                    data = json.loads(report.read_bytes())
                    del data["tsv"]
                    report.write_text(json.dumps(data), encoding="utf8")
                    page = root/side/"index.html"
                    prefix, rest = page.read_text(encoding="utf8").split(
                        '<script id="data" type="application/json">')
                    raw, suffix = rest.split("</script>", 1)
                    embedded = json.loads(raw)
                    del embedded["speech"]["tsv"]
                    page.write_text(prefix + '<script id="data" type="application/json">' +
                                    json.dumps(embedded) + "</script>" + suffix, encoding="utf8")
                info["files"] = manifest(root/"A")
                receipt.write_text(json.dumps(info), encoding="utf8")
            verify(root, self.movie, tsv_sha256=self.actual, tsv_count=4)
            with self.assertRaises(IntakeError):
                verify(root, self.movie, tsv_sha256=self.full, tsv_count=4)

    def test_missing(self):
        root = build(self.movie, self.movie.parent)
        with self.assertRaisesRegex(IntakeError, "нет TSV"):
            verify(root, self.movie, tsv_count=4)

    def test_cli(self):
        for number, code, fragment in [("4", 0, "Текст не проверен"), ("2", 2, "строк")]:
            p = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("verify.py")),
                                self.ready, self.movie, "--tsv-count", number],
                               capture_output=True, text=True, timeout=20)
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertIn(fragment, p.stdout)
