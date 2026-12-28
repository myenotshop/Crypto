"""Generated video only. Check both review pages, journal and own declarations."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from media import Track, aspect, fingerprint
from review import build
from test_action_geometry import ff
from test_journal import js
from test_navigation import DOM
from verify import verify


CHECK = """
const warning=el("orientation").textContent||"";
if(warning)assert.ok(el("coverage").textContent.includes(warning));
el("memo").value="Контроль";
el("begin").value="0";el("finish").value="0.5";
addNote(true);
console.log(snapshot());
"""

RESTORE = """
const warning=el("orientation").textContent||"";
restore(saved);
assert.equal(notes.length,1);
const raw=snapshot();
readFile({target:{files:[{size:raw.length,text:async()=>raw}]}},true).then(()=>{
 const result=JSON.parse(declaration());
 if(warning)assert.ok(result.warnings.includes(warning));
 assert.deepEqual(result.gaps.frames,[[0,f.length]]);
 console.log(JSON.stringify([warning,result]));
});
"""


class ReviewGeometry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def movie(self, name, *ratios):
        src = self.root / (name + ".mp4")
        raw = src.with_suffix(".264")
        raw.write_bytes(b"".join(ff(
            "-f", "lavfi", "-i", f"testsrc2=s=192x108:r=12:d=1,setsar={r}",
            "-c:v", "libx264", "-bf", "0", "-g", "6", "-f", "h264", "-"
        ) for r in ratios))
        ff("-i", raw, "-c", "copy", src)
        return src

    def check_pair(self, path):
        digest = fingerprint(path)
        ready = build(path, self.root)
        verify(ready, path)
        self.assertEqual(digest, fingerprint(path))
        pair = {}
        for side in "AB":
            page = ready / side / "index.html"
            saved = js(page, CHECK, side=side)
            warning, pair[side] = json.loads(js(page, RESTORE, saved, side))
        self.assertEqual(pair["A"]["warnings"], pair["B"]["warnings"])
        if warning:
            html = Path(__file__).with_name("compare.html").read_text(encoding="utf8")
            script = html.split("<script>")[1].split("</script>")[0]
            check = "display(advance(" + json.dumps(pair) + "));console.log(field('summary').textContent)"
            summary = subprocess.check_output(["node", "-"], input=(DOM + script + check).encode(),
                                              timeout=15).decode()
            self.assertEqual(summary.count(warning), 2)
        return warning

    def test_webm(self):
        path = self.root / "web.webm"
        ff("-f", "lavfi", "-i", "testsrc2=s=160x96:r=8:d=1,setsar=1/2", "-c:v", "libvpx-vp9", path)
        self.assertIn("1:2", self.check_pair(path))

    def test_visible_change(self):
        for ratio in (0, 1):
            self.assertEqual(self.check_pair(self.movie(str(ratio), ratio)), "")
        notice = self.check_pair(self.movie("change", 0, 2))
        self.assertIn("2:1", notice)
        self.assertIn("№12", notice)
        self.assertRegex(notice, r"PTS (0\.99999\d|1) с")

    def test_matrices(self):
        base = self.movie("base", 1)
        frame = self.root / "frame.mp4"
        ff("-i", base, "-c", "copy", "-bsf:v", "h264_metadata=display_orientation=insert:rotate=90", frame)
        self.assertIn("в кадре №0", self.check_pair(frame))
        both = self.root / "both.mp4"
        ff("-display_rotation", "90", "-i", base, "-c", "copy", "-aspect", "32:9", both)
        notice = self.check_pair(both)
        self.assertIn("90°", notice)
        self.assertIn("2:1", notice)
        self.assertNotIn("в кадре №", notice)

    def test_bounded(self):
        self.assertEqual(aspect("6:6"), "1:1")
        t = Track(dict(time_base="1/10", codec_type="video", sample_aspect_ratio="1:2"))
        for n in range(100):
            t.add(dict(pts=n, duration=1, sample_aspect_ratio=f"{n+1}:1"))
        self.assertEqual(len(t.geometry["pixel_ratios"]), 8)
        self.assertTrue(t.geometry["more_ratios"])
        self.assertEqual(t.geometry["change_pts_s"], 0.1)
