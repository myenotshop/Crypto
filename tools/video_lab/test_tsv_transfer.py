"""V10. Synthetic fixtures only unless a local TSV path is explicitly provided."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import tempfile
import unittest
from unittest.mock import patch, Mock

import own
import review
from media import IntakeError
from test_integrity import make
from timeline import inspect_tsv
from verify import verify, verify_single


class Transfer(unittest.TestCase):
    raw = b"\xef\xbb\xbf1\t0:00\t A \r\n2\t0:01\tB\tC\r\n3\t0:01\tD\r\n4\t0:03\tend\r\n"

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.video = make(cls.root, "movie.mp4", "-c:v", "mpeg4")
        cls.tsv = cls.root/"test.tsv"
        cls.digest = hashlib.sha256(cls.raw).hexdigest()

    def setUp(self):
        self.tsv.write_bytes(self.raw)

    def build(self, **kw):
        return review.build(self.video, self.root, clock="video", captions=self.tsv,
                            offset_ms=125, **kw)

    def test_damage(self):
        a, b, c, d = self.raw.splitlines(True)
        variants = (a+b+d, a+b+d.replace(b"4", b"3"), a+c+b+d,
                    a+b.replace(b"B\tC", b"D")+c.replace(b"D", b"B\tC")+d,
                    a+b.replace(b"0:01", b"0:02")+c+d, a+b+c+d.replace(b"end", b"xyz"),
                    a+b+b+c+d, a+b+c+d+d.replace(b"4", b"5"), a+b, self.raw[:-3])
        for variant in variants:
            with self.assertRaises(ValueError):
                inspect_tsv(variant, digest=self.digest)
        self.tsv.write_bytes(a+b)
        with self.assertRaisesRegex(IntakeError, "сумма"):
            self.build(tsv_sha256=self.digest)
        with self.assertRaisesRegex(IntakeError, "строк"):
            self.build(tsv_count=4)
        ready = self.build()
        state = json.loads((ready/"A/speech/result.json").read_bytes())
        self.assertIsNone(state["tsv"]["reference_sha256"])
        self.assertEqual(state["tsv"]["count"], 2)
        self.tsv.write_bytes(self.raw)
        with self.assertRaisesRegex(IntakeError, "строка 3"):
            verify(ready, self.video, self.tsv)

    def test_before_receipt(self):
        original = review.page

        def broken(folder, speech, screen):
            speech["captions"]["rows"].pop(2)
            return original(folder, speech, screen)

        with patch.object(review, "page", broken), self.assertRaisesRegex(
                IntakeError, "A/speech/result[.]json · строка 3 · number"):
            self.build()

    def test_independent(self):
        ready = self.build(tsv_sha256=self.digest.upper(), tsv_count=4)
        verify(ready, self.video, self.tsv, self.digest)
        for labels in ("A", "B", "AB"):
            paths = [ready/side/"speech/result.json" for side in labels]
            good = paths[0].read_bytes()
            for key, value in (("text","X"), ("number", True), ("stamp","0:02"),
                               ("end_pts_s",2), ("start_pts_s",1), ("video_s",1)):
                data = json.loads(good)
                data["captions"]["rows"][1][key] = value
                for p in paths:
                    p.write_bytes(json.dumps(data).encode())
                with self.assertRaisesRegex(IntakeError, labels[0]+"/speech/result.json · строка 2 · "+key):
                    verify(ready, self.video, self.tsv)
                for p in paths:
                    p.write_bytes(good)
        (ready/"B").rename(ready.parent/"unused")
        single = ready.rename(ready.parent/"single")
        trusted = hashlib.sha256((single/"receipt.json").read_bytes()).hexdigest()
        self.assertEqual(verify_single(single, trusted)[0], "A")

    def test_reopen(self):
        from reopen import reopen
        ready = self.build()
        ui = Mock()
        ui.file.side_effect = [ready/"receipt.json", self.video, self.tsv]*2
        ui.choice.side_effect = ["A", "external"]*2
        ui.reference.return_value = (None, None)
        ui.confirm.return_value = True
        launch = Mock()
        reopen(ui, launch)
        self.tsv.write_bytes(self.raw[:-3])
        with self.assertRaisesRegex(IntakeError, "строка 4"):
            reopen(ui, launch)
        launch.assert_called_once()

    def test_dialog(self):
        ui = Mock()
        ui.file.side_effect = [self.video, self.tsv]*2
        ui.choice.side_effect = ["sub","video"]*2
        ui.offset.return_value = 0
        ui.reference.return_value = (self.digest, 4)
        self.assertEqual(own.plan(ui)[1]["tsv_sha256"], self.digest)
        self.tsv.write_bytes(self.raw.replace(b"0:01", b"0:92"))
        with self.assertRaisesRegex(IntakeError, "строка 2"):
            own.plan(ui)


@unittest.skipUnless(os.environ.get("ENOT_LOCAL_TSV"), "optional full local check")
class LocalTransfer(unittest.TestCase):
    def test_full(self):
        tsv = Path(os.environ["ENOT_LOCAL_TSV"])
        raw = tsv.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        lines = [s.split("\t", 2) for s in raw.decode("utf-8-sig").replace("\r\n", "\n")
                 .removesuffix("\n").split("\n")]
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp)/"test.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-f","lavfi","-i",
                            "color=green:s=48x48:r=1:d=7680","-c:v","libx264",str(video)], check=True)
            ready = review.build(video, tmp, captions=tsv, clock="video", offset_ms=125,
                                 tsv_sha256=digest, tsv_count=len(lines))
            verify(ready, video, tsv, digest)
            receipt = json.loads((ready/"receipt.json").read_bytes())
            print("Build seconds, bytes", receipt["elapsed_s"], receipt["bytes_both"])
            for label in "AB":
                path = ready/label
                self.assertTrue((path/"speech/source.tsv").read_bytes() == raw)
                html = (path/"index.html").read_text(encoding="utf8")
                embedded = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
                rows = embedded["speech"]["captions"]["rows"]
                self.assertEqual(len(rows), len(lines))
                for i, ((n, stamp, txt), row) in enumerate(zip(lines, rows), 1):
                    sec = sum(int(v)*60**k for k,v in enumerate(stamp.split(":")[::-1]))
                    self.assertTrue(i == int(n) == row["number"] and
                                    (stamp, txt) == (row["stamp"], row["text"]) and
                                    row["end_pts_s"] is None and row["start_pts_s"] == sec+.125,
                                    f"{label} row {i}")
                if shutil.which("node"):
                    from test_journal import js
                    js(path/"index.html", """
assert.equal(el("cues").children.length,cues.length);
assert.ok(el("sound").textContent.includes(s.tsv.last_stamp));
el("filter").oninput({target:{value:"never-match-fixture-97021"}});
assert.equal(el("visible").textContent,"Видно 0 из "+cues.length);
el("filter").oninput({target:{value:""}});
assert.equal(el("visible").textContent,"Видно "+cues.length+" из "+cues.length);
assert.ok(el("cues").children.every((b,i)=>b.textContent.endsWith(cues[i].text)));
""",side=label)
                print(label, len(rows), sum("same_start" in r["flags"] for r in rows))
