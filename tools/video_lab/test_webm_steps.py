"""Independent WebM with a constant picture, tone and two changes of rate."""
import json
import subprocess
import tempfile
from pathlib import Path
from review import build

import shutil
import unittest
from test_change_history import exports, run_pair
from test_journal import js


def make(root,delay):
    path=root/'test.webm'
    expr=(r"settb=1/1000,setpts=40*N+460*min(N\,20)+460*max(0\,N-121)+"+str(delay-40)+r"*gte(N\,71)")
    subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi',
                    '-i','color=s=80x60:r=25','-f','lavfi','-i','sine=f=320:d=25',
                    '-vf',expr,'-frames:v','141','-enc_time_base','1/1000','-fps_mode','passthrough',
                    '-c:v','libvpx-vp9','-c:a','libopus',str(path)],check=True,timeout=20)
    a=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v',
                    '-show_entries','frame=pts,duration','-of','json',str(path)],timeout=10))['frames']
    print(a[69:73])
    return path,a

@unittest.skipUnless(all(map(shutil.which, ("ffmpeg","ffprobe","node"))), "needs codecs and Node")
class StartSteps(unittest.TestCase):
    def test_inferred(self):
        for delay in (450,600):
            with self.subTest(delay=delay), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                video,pts=make(root,delay)
                self.assertEqual([p["pts"] for p in pts[70:72]],[12000,12000+delay])
                directory=build(video,root,budget=0)
                pair=exports(directory)
                for side in "AB":
                    c=pair[side]["changes"]
                    row,=[r for r in c["suspects"] if r[0]==12]
                    self.assertIn(12+delay/1000,[row[1],*row[4:5]])
                    if pts[70].get("duration")==500:
                        self.assertEqual(row[2],"localStep")
                        self.assertEqual(c["breaks"],[] if delay==450 else [[12.5,12.6]])
                    js(directory/side/"index.html", """
show(12);assert.match(el("note").textContent,/Шаг между началами 12–12[.]/);
const flat=Array.from({length:60},(_,i)=>[i,i,"identical",[],i?"gap":null,i+.02]);
assert.deepEqual(possiblePauses(flat),[]);
flat[10][5]=10.5;flat[11][0]=11.8;
const combo=possiblePauses(flat).find(r=>r[0]===10);
assert.deepEqual(combo.slice(0,3),[10,10.5,"localFrame"]);
assert.deepEqual(combo.slice(4),[11.8,1.5]);
""",side=side)
                run_pair(pair,"""
const idx=pair.A.changes.suspects.findIndex(r=>r[0]===12);
field("riskNumber").value=String(idx+1);
field("riskGo").onclick();
assert.match(field("riskRange").textContent,/12–12[.]/);
later();
const q=structuredClone(pair);
for(const s of "AB")q[s].changes.suspects=[[12,12.2,"stretch",null,12.45,.06]];
display(advance(q));
assert.match(field("riskRange").textContent,/также шаг между началами 12–12.45/);
for(const bad of [12,12.2,1e8,null,"12.45"]){
 for(const s of "AB")q[s].changes.suspects[0][4]=bad;
 assert.throws(()=>advance(q));
}
""")
