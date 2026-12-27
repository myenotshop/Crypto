"""Silent VP9 fixture with two gaps, coincident hits and a gradual edit."""
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from review import build
from test_change_history import exports, run_pair


def recording(root):
    data = bytearray()
    for i in range(96):
        pixels = bytearray([50]) * (96 * 64)
        # Cell 0 changes through the first gap, then freezes.
        pixels[1] = 210 if min(i, 72) % 2 else 50
        if i == 19 or i >= 32:
            pixels[18*96 + 55] = 180  # 6
        if i >= 32:
            pixels[34*96 + 54] = 180  # 10
        if i >= 48:
            pixels[2:10] = bytes([170])*8
        if i >= 55:
            pixels[53*96 + 80] = 51 + min(i-55, 16)  # 15
        data.extend(pixels)
    path = root / "interval.webm"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-f","rawvideo",
                    "-pix_fmt","gray","-s","96x64","-r","8","-i","-","-vf",
                    r"setpts=PTS+gte(N\,48)*320+gte(N\,83)*24","-fps_mode","passthrough",
                    "-c:v","libvpx-vp9","-lossless","1",str(path)],input=data,check=True,timeout=30)
    return path


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class PauseContext(unittest.TestCase):
    def test_recording(self):
        for threshold in (1, 8):
            with self.subTest(threshold=threshold), TemporaryDirectory() as tmp:
                root=Path(tmp)
                ready=build(recording(root),root,threshold=threshold,budget=0)
                pair=exports(ready)
                logs=[(ready/s/"screen/frames.jsonl").read_bytes() for s in "AB"]
                self.assertEqual(logs[0],logs[1])
                hits=[json.loads(line)["hits"] for line in logs[0].splitlines()]
                self.assertEqual(len(hits),96)
                self.assertEqual(hits[32],[0,6,10])
                self.assertEqual(hits[48],[0])
                first=next(i for i,h in enumerate(hits) if 15 in h)
                self.assertEqual(first,55 if threshold==1 else 62)
                ranks={i:max(i-1-next((j for j in range(i-1,0,-1) if k in hits[j]),0)
                             for k in h) for i,h in enumerate(hits) if i and h}
                order=sorted(ranks,key=lambda i:(-ranks[i],i))
                for side in pair.values():
                    self.assertEqual(side["changes"]["breaks"],[[6,46],[50.375,53.375]])
                    self.assertEqual([r[0] for r in side["changes"]["entries"]],sorted(ranks))
                print(threshold,first,len(order),order.index(48)+1,flush=True)
                run_pair(pair,"const order="+json.dumps(order)+";"+r"""
const pause=field("byPause");
function choose(){pause.checked=true;pause.onchange()}
function lines(){
 let s=rows();
 while(!field("changeNext").disabled){field("changeNext").onclick();s+="\n"+rows()}
 return s.split("\n");
}
const row=(ls,i)=>ls.find(l=>l.includes("№"+i+" "));
choose();
const allRows=lines();
assert.deepEqual(allRows.map(l=>Number(l.match(/№(\d+)/)[1])),order);
assert.match(row(allRows,32),/по ячейкам 0=0, 6=11, 10=31/);
assert.match(row(allRows,48),/без срабатывания 0 .*разрыв видео 6–46 с/);
assert.equal(allRows.filter(l=>l.includes("разрыв видео")).length,1);
field("changeTime").value="46";field("changeJump").onclick();
assert.match(rows(),/→ Кадр №48 .*разрыв видео 6–46 с/);
later();choose();assert.match(row(lines(),48),/разрыв видео/);
delete pair.B.changes.breaks;
display(advance(pair));choose();assert.match(info(),/данные о разрывах неполны/);
""")
