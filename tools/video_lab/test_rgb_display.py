"""Display transforms, holds and a noisy field. Uses generated RGB only."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from review import build
from test_journal import js
from verify import verify


@unittest.skipUnless(all(map(shutil.which, ("node", "ffmpeg", "ffprobe"))), "video tools")
class Display(unittest.TestCase):
    def test_display(self):
        # One red component per tile. The strongest step shares a frame with noise.
        raw = bytearray([45] * (80*48*3))
        altered = raw.copy()
        for k in range(16):
            altered[3*(80*(12*(k//4)+4)+20*(k%4)+5)] += 126 if k == 3 else 2
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/"still.mp4"
            def ff(*args, data=None):
                return subprocess.check_output(["ffmpeg","-v","error",*args],input=data,timeout=30)
            ff("-f","rawvideo","-s","80x48","-pix_fmt","rgb24","-framerate","5",
               "-i","-", "-vf", "setpts=PTS+17*gte(N\\,4)", "-fps_mode","vfr",
               "-c:v","libx264rgb","-bf","0","-qp","0",str(src),data=raw*3+altered*6)
            options = [("",1)]
            if b"display_vflip" in ff("-hide_banner","-h","full"):
                options += [("vflip",8),("hflip",1)]
            for flip, threshold in options:
                path = src
                if flip:
                    path = root/(flip+".mp4")
                    ff("-display_"+flip,"-i",str(src),"-c","copy",str(path))
                ready = build(path,root,threshold=threshold)
                verify(ready,path)
                for side in "AB":
                    result = js(ready/side/"index.html", CHECK, side=side)
                    print(flip, threshold, side, result)
                    self.assertIn("pass",result)
                    self.assertEqual("Зеркальное отражение" in result, bool(flip))


CHECK = """
const snap=()=>JSON.stringify([book,notes,marks,screenChanges(f,d.threshold)]);
const initial=snap();
assert.ok(held.has(f[3]));
assert.equal(f[3][2],"candidate");
console.log(el("orientation").textContent);
for(const method of ["next","change","rgbForward","jump"]){
 show(f[2][0]);
 if(method==="jump")el("time").value=f[3][0]+1;
 el(method).onclick();
 assert.equal(current,3,method);
 const note=el("note").textContent;
 assert.match(note,/Долгий кадр/);
 assert.match(note,/Покрытие не подтверждено/);
 assert.match(note,/ячейки 0, 1, 2, 3, .*14, 15/);
 assert.match(note,/3 → 126/);
 assert.ok(note.includes(d.threshold===1?"15 → 2":"15 → <8"));
 assert.ok(!covered);
 assert.equal(el("before").hidden,false);
 assert.match(el("after").src,/000000003.png$/);
 assert.equal(snap(),initial);
}
assert.match(weakCells(f[3].slice(0,10)),/место неизвестно/);
assert.match(el("gridHint").textContent,/12–15/);
console.log("pass");
"""
