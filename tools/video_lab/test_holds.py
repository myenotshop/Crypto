"""Synthetic MP4 and the local page only. No real lesson or ASR."""
from pathlib import Path
import shutil
import tempfile
import unittest

from review import build
from speech import align
from test_alignment import encode
from test_journal import js
from verify import verify


class Edges(unittest.TestCase):
    def test_clock(self):
        rows = align(b"1\n00:00:00,100 --> 00:00:00,200\nA\n", ".srt", .7,
                     dict(first_pts_s=.7, last_end_s=1), None)["rows"]
        self.assertEqual((rows[0]["start_pts_s"], rows[0]["end_pts_s"]), (.8, .9))

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_hold_and_cut(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sub = root / "метки.srt"
            sub.write_text("1\n00:00:00,033 --> 00:00:00,080\nРаз\n\n"
                           "2\n00:00:01,500 --> 00:00:01,700\nДва\n", encoding="utf8")
            for b in ("0", "3", "clock"):
                with self.subTest(mode=b):
                    src = root / (b+".mp4")
                    rate = "30000/1001" if b == "clock" else "12"
                    vf = "null" if b == "clock" else "select='lt(n,12)+gte(n,30)'"
                    encode(src, "-f", "lavfi", "-i", f"testsrc2=s=160x90:r={rate}:d=4",
                           "-f", "lavfi", "-i", "sine=r=48000:d=4", "-vf", vf,
                           "-fps_mode", "passthrough", "-c:v", "libx264",
                           "-bf", "0" if b == "clock" else b, "-c:a", "aac")
                    ready = build(src, root, captions=sub, clock="video")
                    verify(ready, src)
                    page = ready/"A/index.html"
                    js(page, """
el("cues").children[0].onclick();
el("begin").value=".2";el("finish").value=".4";
el("cues").children[1].onclick();
el("markAudio").onclick();assert.equal(marks.length,0);
el("begin").value="1.5";el("finish").value="1.7";
el("markAudio").onclick();assert.match(el("markStatus").textContent,/Звук · 1.5–1.7/);
el("markAudio").onclick();assert.equal(marks.length,1);
el("begin").value="1.6";el("finish").value="2";
el("markAudio").onclick();assert.match(el("remaining").textContent,/Звук · 0–1.5, 2–/);
""")
                    if b == "clock":
                        js(page, """
el("cues").children[0].onclick();assert.equal(target,.033);
assert.match(el("note").textContent,/1 мс/);
el("next").onclick();assert.equal(current,1);
assert.equal(holds.length,0);
el("peak").onclick();assert.ok(current>1&&target<1.5);
assert.equal(f[current][6],Math.max(...f.filter(r=>r[0]>f[1][0]&&r[0]<1.5).map(r=>r[6])));
""")
                    else:
                        js(page, """
el("cues").children[1].onclick();
assert.match(el("note").textContent,/не подтверждено/);
assert.equal(covered,false);
if(held.has(f[current])&&f[current][2]==="candidate"){
 assert.match(el("note").textContent,/На начало кадра/);
 assert.equal(el("after").hidden,false);
 assert.match(el("right").textContent,new RegExp("№"+current+" · "+f[current][0]+" с$"));
}else assert.ok(el("after").hidden);
assert.ok(!validMark(["Экран",0,4]));
assert.ok(validMark(["Экран",0,.8]));
assert.ok(validMark(["Экран",2.5,3]));
assert.ok(validMark(["Звук",1.5,1.7]));
const item=JSON.parse(snapshot());item.marks=[["Экран",1.5,1.7]];
assert.throws(()=>restore(JSON.stringify(item)));
if(f[11][5]===2.5){
 assert.ok(m.flags.includes("possible_video_hold"));
 assert.equal(m.timestamps,"unknown");
 assert.match(el("holes").textContent,/долгий кадр/);
}else assert.ok(m.flags.includes("timestamp_gap"));
""")
