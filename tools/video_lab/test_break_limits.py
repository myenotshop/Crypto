"""Constant screen, irregular sampling and a dense detector index."""
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from review import build
from test_change_history import exports, run_pair
from test_journal import js


def scene(root, codec):
    movie = root / ("still.webm" if codec == "vp9" else "still.mp4")
    opts = (["-c:v", "libvpx-vp9", "-lossless", "1"] if codec == "vp9"
            else ["-c:v", "libx264", "-bf", "0"])
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
                    "-pix_fmt","gray","-s","96x64","-r","10","-i","-",
                    "-vf", r"setpts=PTS+gte(N\,8)*90+gte(N\,9)*20+gte(N\,31)",
                    "-fps_mode", "passthrough", *opts, str(movie)], input=bytes([80])*96*64*40, check=True, timeout=20)
    return build(movie, root, threshold=8, budget=0)


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class Limits(unittest.TestCase):
    def test_dense(self):
        with TemporaryDirectory() as tmp:
            path = scene(Path(tmp), "vp9")
            js(path/"A"/"index.html", """
const rows=Array.from({length:200002},(_,i)=>[i,i,i?"candidate":"first",[1],
  [8,9,31].includes(i)?"gap":"continuous",i+.5,30]);
for(const n of [200000,200001]){
 const c=screenChanges(rows.slice(0,n+1),8);
 assert.equal(c.count,n);
 assert.equal(c.entries===null,n>200000);
 assert.deepEqual(c.breaks,[[7.5,8],[8.5,9],[30.5,31]]);
}
""")

    def test_still(self):
        for codec in ("vp9","avc"):
            with self.subTest(codec=codec), TemporaryDirectory() as tmp:
                folder=scene(Path(tmp),codec)
                pair=exports(folder)
                src = next(Path(tmp).glob("still.*"))
                frames = json.loads(subprocess.check_output([
                    "ffprobe","-v","error","-show_entries","frame=pts_time,duration_time,pkt_duration_time",
                    "-of","json",str(src)],timeout=10))["frames"]
                self.assertEqual([float(frames[i]["pts_time"]) for i in (7,8,9,30,31)],
                                 [.7,9.8,11.9,14,14.2])
                expected = []
                for i, end in ((7,.8),(8,9.9),(30,14.1)):
                    row = frames[i]
                    duration = row.get("duration_time",row.get("pkt_duration_time"))
                    if duration and float(duration)==.1:
                        expected.append([end,float(frames[i+1]["pts_time"])])
                for x in pair.values():
                    self.assertEqual(x["changes"]["breaks"], expected)
                run_pair(pair, """
const c=pair.A.changes;
assert.match(field("breakInfo").textContent,/отмеченных/i);
if(c.breaks.length===0){
 assert.equal(c.uncertainTiming,true);
 assert.match(field("breakInfo").textContent,/могли не попасть/);
}
""")
