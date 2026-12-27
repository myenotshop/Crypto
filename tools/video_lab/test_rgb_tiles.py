"""Independent pixel oracle for whole-recording navigation. No private inputs."""
from contextlib import nullcontext
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from review import build
from test_journal import js


def oracle(a, b, w, h):
    cells = set()
    area = 0
    for p in range(w*h):
        if a[3*p:3*p+3] != b[3*p:3*p+3]:
            y, x = divmod(p, w)
            # Invert integer grid cuts, including their first and last pixel.
            cells.add(4*((4*y+3)//h) + (4*x+3)//w)
            area += 1
    return [sorted(cells), area]


@unittest.skipUnless(all(map(shutil.which, ("node", "ffmpeg", "ffprobe"))), "video tools")
class Tiles(unittest.TestCase):
    def test_faces(self):
        w, h = 67, 53
        base = bytes([70, 35, 94]) * (w*h)
        frames = [base]
        for i in range(16):
            image = bytearray(frames[-1])
            for x, y in [(i%4*w//4, i//4*h//4), ((i%4+1)*w//4-1, (i//4+1)*h//4-1)]:
                image[3*(w*y+x)+i%3] += (3, 1, 2, 10)[i%4]
            frames.append(bytes(image))
        frames.extend([frames[-1], base, base])
        expected = {str(i): oracle(frames[i-1], frames[i], w, h)
                    for i in range(1,len(frames)) if frames[i]!=frames[i-1]}
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"corners.mp4"
            rot = Path(tmp)/"portrait.mp4"
            def ff(*args, data=None):
                return subprocess.check_output(["ffmpeg","-v","error",*args], input=data, timeout=20)
            ff("-f","rawvideo","-s",f"{w}x{h}","-pix_fmt","rgb24","-i","-",
               "-c:v","libx264rgb","-qp","0",str(src),data=b"".join(frames))
            if b"display_rotation" in ff("-hide_banner","-h","full"):
                ff("-display_rotation","90","-i",str(src),"-c","copy",str(rot))
            else:
                ff("-i",str(src),"-c","copy","-metadata:s:v:0","rotate=90",str(rot))
            for path, threshold in ((src,8),(rot,1)):
                raw = ff("-noautorotate","-i",str(path),"-f","rawvideo","-pix_fmt","rgb24","-")
                self.assertEqual(raw,b"".join(frames))
                with patch("screen.np", None) if path==rot else nullcontext():
                    ready = build(path,Path(tmp),threshold=threshold,budget=0)
                for side in "AB":
                    page = ready/side/"index.html"
                    script = "const oracle="+json.dumps(expected)+";"+CHECKS
                    print(side, threshold, js(page,script,side=side))


CHECKS = """
assert.equal(!!rotation,d.threshold===1);
const keys=Object.keys(oracle).map(Number);
assert.deepEqual([...rgbIndex(f).steps],keys);
const old=f.map(row=>row[8]==null?row.slice(0,9):row);
assert.deepEqual(screenChanges(f,d.threshold),screenChanges(old,d.threshold));
assert.equal(f[1][3].length,d.threshold===1?1:0);
assert.equal(weakCells(f[17]),"");
for(const dir of ["Forward","Back"]){
 show(dir==="Forward"?f[0][0]:f.at(-1)[0]);
 for(const i of dir==="Forward"?keys:[...keys].reverse()){
  el("rgb"+dir).onclick();
  assert.equal(current,i);
  const [tiles,area]=oracle[i];
  assert.equal(f[i][9],area);
  for(const id of ["rgbInfo","note"]){
   const label=el(id).textContent;
   const found=label.match(/относительно предыдущего кадра изменились ячейки ([0-9, ]+)/);
   assert.ok(found,label);
   assert.deepEqual(found[1].split(",").map(Number),tiles);
   assert.equal(label.includes("до поворота"),!!rotation);
  }
 }
}
console.log("extra bytes",JSON.stringify(f).length-JSON.stringify(old).length);
"""
