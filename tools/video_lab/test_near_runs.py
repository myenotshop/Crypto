"""Compare the independent navigation index against raw decoded RGB."""
from pathlib import Path
import json
import random
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import screen
from review import build
from test_journal import js


def oracle(frames):
    def difference(a,b):
        return max(abs(x-y) for x,y in zip(a,b))

    start = 0
    result = []
    while start < len(frames):
        steps, offsets = [], []
        for i in range(start+1, len(frames)):
            step = difference(frames[i],frames[i-1])
            offset = difference(frames[i],frames[start])
            if max(step,offset)>2:
                break
            steps.append(step)
            offsets.append(offset)
        if any(steps):
            result.append([start,start+len(steps),False,max(steps),max(offsets),sum(map(bool,steps))])
        start += len(steps)+1
    return result


class NearTests(unittest.TestCase):
    def test_drift_noise_and_boundary(self):
        for backend in (screen.np,None):
            with patch.object(screen,"np",backend):
                group = screen.NearRun()
                values = [100,101,102,103,104,104,103,101,103,104]
                observed = [group.add(bytes([v]),abs(v-values[i-1]) if i else None,
                                      {5:"gap",9:"overlap"}.get(i,"continuous"))
                            for i,v in enumerate(values)]
                self.assertEqual(observed,[None,1,2,None,1,None,1,None,2,None])
                rng = random.Random(31)
                ref = bytes([90])*262146
                group = screen.NearRun()
                group.add(ref,None,None)
                for i in range(30):
                    frame = ref[:-2]+bytes([rng.randint(89,91),90])
                    self.assertEqual(group.add(frame,abs(frame[-2]-ref[-2]) if i==0 else
                                               abs(frame[-2]-last[-2]),"unknown"),abs(frame[-2]-90))
                    last = frame
                group.add(ref,abs(last[-2]-90),"continuous")
                self.assertEqual(group.add(ref[:-1]+b'[',1,"continuous"),1)
                self.assertIsNone(group.add(ref[:-1]+b']',2,"continuous"))

    @unittest.skipUnless(all(map(shutil.which, ("node","ffmpeg","ffprobe"))), "Node and codecs")
    def test_two_copies(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            size = 96*64*3
            base = bytes(80+(i//3%13)*9 for i in range(size))
            frames = []
            for level in [0,0,0,1,0,0,0,9,0,1,2,3,4,5,6,7,7]:
                rgb = bytearray(base)
                for x in range(96):
                    rgb[3*(96*20+x)] += level
                frames.append(bytes(rgb))
            for lossless in (True,False):
                path = root/("line.mp4" if lossless else "compressed.mp4")
                options = ["libx264rgb","-qp","0"] if lossless else ["libx264","-crf","23","-pix_fmt","yuv420p"]
                subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","rgb24",
                                "-s","96x64","-r","25","-i","-","-c:v",*options,"-bf","0",str(path)],
                               input=b"".join(frames),check=True,timeout=20)
                raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),
                                               "-f","rawvideo","-pix_fmt","rgb24","-"],timeout=20)
                self.assertEqual(len(raw),len(frames)*size)
                expected = oracle([raw[i:i+size] for i in range(0,len(raw),size)])
                if lossless:
                    self.assertEqual(raw,b"".join(frames))
                    self.assertEqual(expected,[[0,6,False,1,1,2],[8,10,False,1,2,2],
                                               [11,13,False,1,2,2],[14,16,False,1,1,1]])
                folder = build(path,root,budget=0)
                for side in "AB":
                    check = "assert.deepEqual(nearRuns(f),"+json.dumps(expected)+");"
                    if lossless:
                        check += r"""
const nearBefore=JSON.stringify([book,notes,marks,screenChanges(f,1)]);
assert.equal(f[3][6],1);
assert.ok(f[3][3].length);
assert.deepEqual(pictureRuns(f),[[0,2,false],[4,6,false],[15,16,false]]);
el("nearNum").value="2";
el("memo").value="текст";el("nearGo").onclick();assert.equal(target,0);
el("memo").value="";a.paused=false;el("nearGo").onclick();assert.equal(target,0);
a.paused=true;el("nearGo").onclick();assert.equal(target,.32);
el("nearMax").onclick();assert.equal(target,0);
assert.match(el("nearInfo").textContent,/№0–6 .*изменений 2 .*соседнему 1, к первому 1/);
assert.equal(JSON.stringify([book,notes,marks,screenChanges(f,1)]),nearBefore);
assert.deepEqual(nearRuns(f.map(r=>r.slice(0,8))),[]);
"""
                    js(folder/side/"index.html",check,side=side)
