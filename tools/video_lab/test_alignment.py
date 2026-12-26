"""Generated files and a simulated HTML player. No actual browser is used."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from review import build
from test_navigation import DOM


def encode(output, *options):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-n", *options,
                    str(output)], check=True, timeout=30)


class Alignment(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    @unittest.skipUnless(shutil.which("node"), "Optional Node test runtime")
    def test_opus(self):
        for shift in (0, 3):
            with self.subTest(shift=shift):
                source = self.root / f"marker-{shift}.webm"
                encode(source, "-f", "lavfi", "-i", "testsrc2=s=96x64:r=8:d=12",
                       "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=12",
                       "-c:v", "libvpx-vp9", "-c:a", "libopus",
                       "-output_ts_offset", str(shift), "-shortest")
                page = (build(source, self.root)/"A/index.html").read_text(encoding="utf8")
                data = page.split('type="application/json">')[1].split("</script>")[0]
                setup = DOM + "document.getElementById('data').textContent=" + json.dumps(data) + ";\n"
                script = page.split("<script>")[1].split("</script>")[0]
                checks = """
// The element reports a span but still seeks on the original clock.
v.duration=12;
v.onloadedmetadata();
v.frame?.(0,{presentedFrames:1, mediaTime:f[0][0]});
show(f[32][0]);
assert.ok(v.currentTime>f[32][0] && v.currentTime<f[33][0],
          JSON.stringify({start:zero, wanted:f[32][0], actual:v.currentTime, msg:el("problem").textContent}));
el("clip").onclick();
assert.equal(v.currentTime,f[32][0]-2);
show(f.at(-1)[0]);
if(zero>1)assert.match(el("problem").textContent,/сопоставить/);
"""
                subprocess.run(["node", "-"], input=(setup+script+checks).encode(), check=True, timeout=8)

    def test_remux(self):
        src = self.root / "clock.mkv"
        movie = self.root / "clock.mp4"
        encode(src, "-f", "lavfi", "-i", "color=s=96x64:r=10:d=2",
               "-f", "lavfi", "-i", "sine=r=48000:d=2", "-c:v", "libx264", "-c:a", "aac")
        encode(movie, "-display_rotation:v:0", "90", "-i", str(src), "-c", "copy")
        ready = build(movie, self.root)
        data = json.loads((ready/"A/speech/result.json").read_bytes())
        self.assertTrue(data["sound"])
        self.assertTrue(data["sound"]["timing_jitter"])
        self.assertEqual(abs(data["media"]["streams"][0]["rotation"]), 90)

    def test_unsafe_drift(self):
        from speech import extract, IntakeError
        for drift, overlap in ((.002, .0002), (.0001, .002)):
            with self.assertRaisesRegex(IntakeError, "audio_clock"):
                extract(None, dict(first_pts_s=0, last_end_s=1, flags=[], overlaps=1,
                                   codec="aac", max_sample_skew_s=drift,
                                   intervals=[dict(from_s=0, to_s=overlap)]), None)

    @unittest.skipUnless(shutil.which("node"), "Optional Node test runtime")
    def test_unreliable_first_frame(self):
        script = Path(__file__).with_name("review.html").read_text(encoding="utf8").split(
            "<script>")[1].split("</script>")[0]
        setup = """
document.getElementById("data").textContent=JSON.stringify({
 frames:[[5,5000,"first",[],null,5.25]],
 speech:{media:{start_s:5,streams:[],container_family:"webm"}}});
"""
        for action in ('delete document.getElementById("movie").requestVideoFrameCallback;',
                       '','v.frame(0,{presentedFrames:2,mediaTime:5});',
                       'v.frame(0,{presentedFrames:1,mediaTime:2});',
                       'v.onseeking();v.frame(0,{presentedFrames:1,mediaTime:0});'):
            body = (action+script if action.startswith("delete") else script+action)
            checks = """
assert.equal(playerOrigin(),null);
el("clip").onclick();
assert.equal(v.currentTime,undefined);
assert.match(el("range").textContent,/недоступен/);
"""
            subprocess.run(["node", "-"], input=(DOM+setup+body+checks).encode(), check=True, timeout=8)
