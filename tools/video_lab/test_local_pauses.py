"""Rate changes must not hide a brief stall in a faster section."""
import json
from pathlib import Path
import random
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from review import build
from test_change_history import exports, run_pair
from test_journal import js


@unittest.skipUnless(all(map(shutil.which, ("ffmpeg","ffprobe","node"))), "FFmpeg and Node required")
class LocalPauses(unittest.TestCase):
    def test_mixed(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            video=root/"steps.mp4"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                "color=c=green:s=96x64:r=25","-frames:v","110","-vf",
                r"setpts=PTS+14*gte(N\,16)+11*max(N-35\,0)","-fps_mode","passthrough",
                "-c:v","libx264","-bf","0",str(video)],check=True,timeout=20)
            pts=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries",
                "frame=pts_time","-of","json",str(video)],timeout=10))["frames"]
            self.assertEqual([float(pts[i]["pts_time"]) for i in (15,16)],[.6,1.2])
            path=build(video,root,budget=0)
            pair=exports(path)
            for x in pair.values():
                self.assertEqual(x["changes"]["breaks"],[])
                hit,=x["changes"]["suspects"]
                self.assertEqual(hit[:3],[.6,1.2,"localFrame"])
                self.assertAlmostEqual(hit[3],.06)
            run_pair(pair,r"""
const before=json(first);
field("riskLongest").onclick();
assert.match(field("riskRange").textContent,/кадр дольше соседних.*0\.06 с/);
assert.equal(json(first),before);
later();
for(const t of [0,-1,.6,null,".06",.04]){
 const q=structuredClone(pair);
 q.B.changes.suspects[0][3]=t;
 if(t!==.04)q.A.changes.suspects[0][3]=t;
 assert.throws(()=>advance(q));
}
""")
            rng=random.Random(29)
            steps=[rng.choice([30,40,50,60,80,100]) for _ in range(400)]
            result=js(path/"A"/"index.html","const jitter="+json.dumps(steps)+";"+r"""
show(.6);assert.match(el("note").textContent,/Местный порог/);
function rows(steps){
 let t=0;
 return [0,...steps].map((dt,i)=>[t+=dt/1000,i,"identical",[],i?"unknown":null,null]);
}
const mixed=Array.from({length:52},(_,i)=>i>=18?2000:40);
assert.deepEqual(possiblePauses(rows(mixed)),[]);
mixed[8]=2650;
const data=rows(mixed), hits=possiblePauses(data);
assert.equal(hits.length,1);
assert.equal(hits[0][2],"localSpacing");
for(const [i,t] of [[0,.32],[1,2.97],[3,.06]])assert.ok(Math.abs(hits[0][i]-t)<1e-9);
assert.equal(localPause(data,data.length-1),null);
mixed[8]=60;assert.deepEqual(possiblePauses(rows(mixed)),[]);
mixed[8]=61;assert.equal(possiblePauses(rows(mixed)).length,1);
const cut=rows(mixed);
cut[8][5]=cut[8][0]+.04;cut[9][4]="gap";
assert.deepEqual(possiblePauses(cut).map(r=>r[2]),["localStep"]);
const noise=possiblePauses(rows(jitter));
console.log(JSON.stringify(["spacing","localSpacing"].map(k=>noise.filter(r=>r[2]===k).length)));
""")
            print("400 jitter steps, global and extra local alerts",result)
