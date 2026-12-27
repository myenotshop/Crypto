"""Synthetic streams, separate PTS evidence and cadence estimates."""
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from review import build
from test_journal import js


def sample(root, webm):
    name = root / ("steps.webm" if webm else "hold.mp4")
    # 25 Hz. Six adjacent starts 15 ticks apart or one 76-tick sample.
    shift = [] if webm else ["-vf", r"setpts=PTS+75*gte(N\,43)", "-fps_mode","passthrough"]
    codec = ["libvpx-vp9", "-lossless", "1"] if webm else ["libx264rgb", "-qp", "0", "-bf", "0"]
    frames = b"".join(bytes([i if webm or not 20 <= i < 60 else 190])*48*32*3
                      for i in range(90))
    subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-s","48x32","-pix_fmt","rgb24",
                    "-r","25","-i","-",*shift,
                    "-c:v",*codec,str(name)], input=frames, check=True, timeout=20)
    if webm:
        # Preserve DefaultDuration even on muxers omitting it for variable rate.
        out = root / "shifted.webm"
        subprocess.run(["ffmpeg","-v","error","-i",str(name),"-c","copy","-bsf:v",
                        r"setts=ts=TS+560*min(6\,max(0\,N-32))",str(out)],check=True,timeout=20)
        name = out
    return build(name, root, budget=0)


@unittest.skipUnless(all(map(shutil.which, ("node","ffmpeg","ffprobe"))), "Node and codecs")
class ScanBoundaries(unittest.TestCase):
    def test_steps(self):
        with TemporaryDirectory() as tmp:
            folder = sample(Path(tmp), True)
            for side in "AB":
                js(folder/side/"index.html", r"""
const scanBefore=JSON.stringify([book,notes,marks,screenChanges(f,8)]);
const scanGaps=f.filter(r=>r[4]==="gap");
assert.equal(scanGaps.length,6);
assert.match(el("scanSummary").textContent,/разрывов 6/);
el("memo").value="оставить";
el("edgeNext").onclick();assert.equal(target,0);
el("memo").value="";
for(let k=0;k<6;k++){
 el("edgeNext").onclick();
 assert.equal(target,f[32+k][0]);
 assert.ok(el("edgeInfo").textContent.includes(f[32+k][5]+"–"+scanGaps[k][0]));
}
assert.ok(el("edgeNext").disabled);
assert.equal(JSON.stringify([book,notes,marks,screenChanges(f,8)]),scanBefore);
""",side=side)

    def test_hold(self):
        with TemporaryDirectory() as tmp:
            folder = sample(Path(tmp), False)
            for side in "AB":
                js(folder/side/"index.html", r"""
el("repeatMax").onclick();
assert.match(el("repeatInfo").textContent,/№20–59 .*предупреждение по времени/);
assert.ok(el("edgeNext").disabled);
assert.match(runWarning([[0],[1],[2,0,0,[],"gap"]],1,false),/после серии/);
assert.match(runWarning([[0],[1],[2,0,0,[],"overlap"]],1,true),/наложение/);
assert.deepEqual(edgeDetail([[0,0,0,[],null,3],[2,1,0,[],"overlap"]],1),
                 [0,"наложение · 2–3 с · кадры №0 и №1"]);
""",side=side)
