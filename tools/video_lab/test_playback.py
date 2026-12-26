"""Exercise the real page script against known media clocks, without a browser."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from review import build
from test_navigation import DOM


@unittest.skipUnless(shutil.which("node"), "Optional Node test runtime")
class Playback(unittest.TestCase):
    def test_player_clocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sub = root / "marks.srt"
            sub.write_bytes(b"1\n00:00:01,000 --> 00:00:07,000\nCheck the tail\n")
            for ext, codec in (("mp4", "libx264"), ("webm", "libvpx-vp9")):
                for rate in ("30", "30000/1001"):
                    for delay in (0, 5):
                        with self.subTest(ext=ext, rate=rate, delay=delay):
                            path = root / f"{delay}-{rate[:4]}.{ext}"
                            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n",
                                "-f", "lavfi", "-i", f"color=red:s=64x48:r={rate}:d=8",
                                "-vf", f"setpts=PTS+{delay}/TB", "-fps_mode", "passthrough",
                                "-c:v", codec, str(path)], timeout=30, check=True)
                            folder = build(path, root, captions=sub, clock="video")
                            page = (folder / "A/index.html").read_text(encoding="utf8")
                            data = page.split('type="application/json">')[1].split("</script>")[0]
                            self.assertEqual(len(json.loads(data)["frames"]), 240)
                            js = DOM + "document.getElementById('data').textContent=" + json.dumps(data) + ";\n"
                            js += page.split("<script>")[1].split("</script>")[0] + CHECKS
                            # Origin is established once per loaded page. Later frame
                            # callbacks track playback, not a second first frame.
                            for origin in sorted({0, json.loads(data)["speech"]["media"]["start_s"]}):
                                with self.subTest(origin=origin):
                                    case = "const origin=" + json.dumps(origin) + ";\n" + js
                                    subprocess.run(["node", "-"], input=case.encode(), timeout=10, check=True)


CHECKS = """
{
 v.frame(0,{presentedFrames:1,mediaTime:f[0][0]-origin});
 v.duration=f.at(-1)[5]-origin;
 v.seekable={length:1,start:()=>m.start_s-origin,end:()=>v.duration};
 v.onloadedmetadata();
 assert.ok(Math.abs(playerOrigin()-origin)<.0005 && playerOrigin()!==null);
 el("cues").children[0].onclick();
 assert.ok(Math.abs(v.currentTime+origin-target)<0.04, 'wrong second');
 el("clip").onclick();
 v.currentTime=m.start_s-origin+3.5;v.ontimeupdate();assert.equal(v.paused,false);
 v.currentTime=v.duration;v.ontimeupdate();assert.equal(v.paused,true);
 for(const row of f){
  show(row[0]);
  const limit=row[5]??f[current+1]?.[0];
  if(row[5]===null)assert.match(el("problem").textContent,/неизвестен/);
  if(limit!==undefined)assert.ok(v.currentTime+origin>row[0] && v.currentTime+origin<limit);
  else assert.equal(v.currentTime+origin,row[0]);
 }
}
el("begin").value=String(f[0][0]);el("finish").value=String(f[1][0]);
el("markVideo").onclick();assert.match(el("journal").value,/Экран/);
assert.equal(el("markAudio").disabled,true);
v.videoWidth=0;v.onloadedmetadata();assert.match(el("problem").textContent,/изображения/);
"""
