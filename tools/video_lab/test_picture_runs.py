"""Find exact repeats independently from presentation time in both copies."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from review import build
from test_journal import js
from test_webm_steps import make


@unittest.skipUnless(all(map(shutil.which, ("node", "ffmpeg", "ffprobe"))), "needs Node and codecs")
class PictureRuns(unittest.TestCase):
    def test_constant_rate(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"still.webm"
            buf = b"".join(bytes([90 if 49<=i<175 else 20+110*(i%2)])*64*48 for i in range(200))
            subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","gray","-s","64x48",
                            "-r","25","-i","-","-c:v","libvpx-vp9","-lossless","1",str(path)],
                           input=buf, check=True, timeout=20)
            directory = build(path,root,budget=0)
            for side in "AB":
                js(directory/side/"index.html", r"""
const before=JSON.stringify(book);
assert.match(el("scanSummary").textContent,/серий 1 .*времени 0$/);
assert.equal(el("timingNext").disabled,true);
el("begin").value="0";
el("repeatMax").onclick();
assert.equal(target,0);
assert.equal(el("begin").value,"0");
el("begin").value="";
el("memo").value="черновик";
el("repeatNext").onclick();
assert.equal(target,0);
assert.equal(el("memo").value,"черновик");
el("memo").value="";
el("repeatNext").onclick();
assert.equal(target,1.96);
assert.match(el("repeatInfo").textContent,/№49–174 .*125 .*1.96–6.96 .* 5 с.*с 7 с/);
assert.equal(el("repeatNext").disabled,true);
assert.equal(JSON.stringify(book),before);
const miniRows=["first","identical","below_threshold","identical","identical","candidate","identical"]
 .map((status,i)=>[i,i,status,[],i===3?"gap":"continuous",i+1]);
assert.deepEqual(pictureRuns(miniRows),[[0,1,false],[2,4,true],[5,6,false]]);
assert.deepEqual(pictureRuns(miniRows.slice(0,1)),[]);
assert.deepEqual(pictureRuns([]),[]);
for(const value of ["", "0","2","-1","0.5","1e0"]){
 el("repeatNum").value=value;
 el("repeatGo").onclick();
 assert.match(el("repeatInfo").textContent,/Укажите/);
 assert.equal(target,1.96);
}
""",side=side)

    def test_mixed_with_audio(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            video,_ = make(root,450)
            directory = build(video,root,budget=0)
            for side in "AB":
                js(directory/side/"index.html", r"""
const before=JSON.stringify([book,notes,marks,screenChanges(f,8)]);
const hits=possiblePauses(f);
const index=hits.findIndex(row=>row[0]===12);
assert.ok(index>=0);
el("timingNum").value=String(index+1);
a.paused=false;el("timingGo").onclick();assert.equal(target,0);
a.paused=true;el("timingGo").onclick();assert.equal(target,12);
assert.match(el("timingInfo").textContent,/12–12.45/);
el("repeatMax").onclick();
assert.equal(target,0);
assert.match(el("repeatInfo").textContent,/№0–140 .*Следующего кадра нет/);
el("timingMax").onclick();
assert.equal(target,hits.reduce((m,x)=>x[1]-x[0]>m[1]-m[0]?x:m)[0]);
if(hits.length>1){
 el("timingNum").value="1";el("timingGo").onclick();
 el("timingNext").onclick();assert.equal(target,hits[1][0]);
 el("timingPrev").onclick();assert.equal(target,hits[0][0]);
}
assert.equal(JSON.stringify([book,notes,marks,screenChanges(f,8)]),before);
""",side=side)
