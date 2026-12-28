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
el("nearFirst").onclick();assert.equal(current,9);
el("nearArea").onclick();assert.equal(current,9);
el("nearMax").onclick();assert.equal(target,0);
assert.match(el("nearInfo").textContent,/№0–6 .*изменений 2 .*соседнему 1, к первому 1/);
assert.equal(JSON.stringify([book,notes,marks,screenChanges(f,1)]),nearBefore);
assert.deepEqual(nearRuns(f.map(r=>r.slice(0,8))),[]);
"""
                    js(folder/side/"index.html",check,side=side)

    @unittest.skipUnless(all(map(shutil.which, ("node","ffmpeg","ffprobe"))), "Node and codecs")
    def test_below_event_threshold(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            video = root / "faint.mp4"
            frames = []
            for n in range(24):
                rgb = bytearray([80,90,100]) * (96*64)
                if n >= 5:
                    rgb[0] += 2
                if 12 <= n < 15:
                    for x in range(72):
                        off = (17*96+x)*3
                        rgb[off:off+3] = bytes([81,91,101])
                frames.append(rgb)
            subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-s","96x64",
                            "-pix_fmt","rgb24","-r","20","-i","-","-c:v","libx264rgb",
                            "-qp","0","-bf","0",str(video)],input=b"".join(frames),
                           check=True,timeout=20)
            folder = build(video,root,budget=0,threshold=3)
            for side in "AB":
                js(folder/side/"index.html",r"""
assert.deepEqual(nearRuns(f),[[0,23,false,2,2,3]]);
assert.deepEqual(f[5][3],[]);
assert.equal(f[5][9],1);
assert.equal(f[12][9],72);
assert.equal(f[15][9],72);
const nearSnapshot=()=>JSON.stringify([book,notes,marks,screenChanges(f,1)]),oldNear=nearSnapshot();
const series=nearRuns(f)[0], stats=nearDetails(f,series);
assert.equal(stats.first,5);
assert.equal(stats.largest,12);
assert.equal(nearDetails(f.map(r=>r.slice(0,9)),series).largest,null);
el("nearNext").onclick();
assert.match(el("nearInfo").textContent,/№5 .*0\.25 с.*72 .*№12.*последним и первым 2/);
el("nearFirst").onclick();assert.equal(current,5);assert.equal(target,.25);
el("memo").value="заметка";el("nearArea").onclick();assert.equal(current,5);
assert.equal(el("memo").value,"заметка");el("memo").value="";
v.paused=false;el("nearArea").onclick();assert.equal(current,5);v.paused=true;
el("nearNum").value="2";el("nearArea").onclick();assert.equal(current,5);
el("nearNum").value="1";el("nearArea").onclick();assert.equal(current,12);
assert.equal(target,.6);assert.match(el("nearInfo").textContent,/№12 .*Сравните с №11/);
assert.equal(f[5][10],1);
assert.equal(f[12][10],112); // tile 0 differs only from its reference
assert.match(el("nearInfo").textContent,/изменились ячейки 4, 5, 6/);
assert.match(el("note").textContent,/по порогу — .*изменились ячейки 4, 5, 6/);
assert.equal(weakCells(f[12].slice(0,10))," · отличие есть, место неизвестно");
assert.equal(weakCells(f[0].slice(0,10)),"");
el("nearGo").onclick();assert.equal(current,0);
const oldArea=f[15][9];f[15][9]=null;el("nearArea").onclick();assert.equal(current,0);
assert.match(el("nearInfo").textContent,/Нет полной площади/);f[15][9]=oldArea;
const savedTime=f[6][0];f[6][0]=f[5][0];el("nearFirst").onclick();
assert.equal(current,0);assert.match(el("nearInfo").textContent,/Одинаковое время/);
f[6][0]=savedTime;assert.equal(nearSnapshot(),oldNear);
""",side=side)

    @unittest.skipUnless(all(map(shutil.which, ("node","ffmpeg","ffprobe"))), "Node and codecs")
    def test_walk_in_both_directions(self):
        with TemporaryDirectory() as tmp:
            video = Path(tmp)/"steps.mp4"
            frames = []
            for i in range(50):
                rgb = bytearray([52 if i < 35 else 95, 64, 96])*(160*96)
                if i >= 4:
                    rgb[0] += 1
                if i == 13:
                    rgb[1::3] = bytes([65])*(160*96)
                if i >= 29:
                    for y in range(10,90):
                        rgb[3*(y*160+145)+2] += 2
                if i >= 37:
                    rgb[-1] += 1
                frames.append(rgb)
            subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-s","160x96",
                            "-pix_fmt","rgb24","-r","25","-i","-","-c:v","libx264rgb",
                            "-qp","0",str(video)],input=b"".join(frames),check=True,timeout=20)
            for threshold in (1,3):
                folder = build(video,Path(tmp),budget=0,threshold=threshold)
                for side in "AB":
                    page = folder/side/"index.html"
                    journal = page.parent/"screen"/"frames.jsonl"
                    before = journal.read_bytes()
                    js(page,r"""
const snapSteps=()=>JSON.stringify([book,notes,marks,f,screenChanges(f,1)]);
const originalSteps=snapSteps();
function goStep(action,idx,ordinal,total=4){
 el("near"+action).onclick();
 assert.equal(current,idx);
 assert.equal(target,idx/25);
 if(ordinal)assert.ok(el("nearInfo").textContent.includes("Изменение "+ordinal+" из "+total+"."));
}
goStep("Forward",4,1);
el("memo").value="Сохранить";goStep("Forward",4);
assert.equal(el("memo").value,"Сохранить");el("memo").value="";
el("begin").value="0";goStep("Forward",4);el("begin").value="";
a.paused=false;goStep("Forward",4);a.paused=true;
v.paused=false;goStep("Forward",4);v.paused=true;
goStep("Forward",13,2);goStep("Forward",14,3);goStep("Forward",29,4);
assert.match(el("nearInfo").textContent,/ячейки 3, 7, 11, 15/);
goStep("Forward",29);assert.match(el("nearInfo").textContent,/больше нет/);
goStep("Back",14,3);goStep("Back",13,2);goStep("Back",4,1);goStep("Back",4);
show(f[20][0]);goStep("Back",14,3);
show(f[20][0]);goStep("Forward",29,4);
el("nearNum").value="02";goStep("Back",29);
el("nearNum").value="2";goStep("Forward",37,1,1);
goStep("Back",37);goStep("Forward",37);
el("nearNum").value="1";goStep("Back",29,4);
goStep("Area",13,2);goStep("First",4,1);
const prevPTS=f[12][0];f[12][0]=f[13][0];goStep("Forward",4);
assert.match(el("nearInfo").textContent,/Одинаковое время/);
f[12][0]=prevPTS;
assert.equal(snapSteps(),originalSteps);
""",side=side)
                    self.assertEqual(journal.read_bytes(),before)

    @unittest.skipUnless(all(map(shutil.which, ("node","ffmpeg","ffprobe"))), "Node and codecs")
    def test_drift_edges_and_orientation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/"source.mp4"
            video = root/"turn.mp4"
            data = bytearray()
            for k in range(19):
                rgb = bytearray([45,66,80])*(128*72)
                rgb[0] += k
                data.extend(rgb)
            subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-s","128x72",
                            "-pix_fmt","rgb24","-i","-","-c:v","libx264rgb","-qp","0",str(src)],
                           input=data,check=True,timeout=20)
            flags = subprocess.check_output(["ffmpeg","-h","full"],stderr=subprocess.DEVNULL,timeout=20)
            before, after = (["-display_rotation","90"],[]) if b"-display_rotation" in flags else (
                [],["-metadata:s:v:0","rotate=90"])
            subprocess.run(["ffmpeg","-v","error",*before,"-i",str(src),"-c","copy",
                            *after,str(video)],check=True,timeout=20)
            folder = build(video,root,budget=0,threshold=8)
            for side in "AB":
                js(folder/side/"index.html",r"""
assert.match(el("scanSummary").textContent,/слабых изменений вне групп 6 /);
assert.equal(nearRuns(f).length,6);
el("nearForward").onclick();
assert.match(el("nearInfo").textContent,/ячейки 0 .*исходная сетка PNG/);
assert.match(el("orientation").textContent,/Поворот в файле 90°/);
el("nearForward").onclick();
el("nearForward").onclick();
assert.equal(current,2);
assert.match(el("nearInfo").textContent,/слабое изменение №2 → №3/);
el("change").onclick();
assert.ok(current>2);
assert.match(el("nearHint").textContent,/назад по времени/);
el("nearNum").value="2";el("nearNum").oninput();
el("nearFirst").onclick();
assert.equal(el("nearHint").textContent,"");
el("nearBack").onclick();
assert.match(el("nearInfo").textContent,/№2 → №3/);
el("nearNum").value="6";el("nearNum").oninput();
assert.match(el("nearHint").textContent,/вперёд по времени/);
el("nearFirst").onclick();el("nearForward").onclick();el("nearForward").onclick();
assert.match(el("nearInfo").textContent,/№17 → №18/);
""",side=side)
