"""Synthetic sources only. Test a different future AND an independent reference decode."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import wave

from action import export, verify_action
from media import IntakeError, fingerprint
from review import build, manifest
from test_integrity import decoded
from test_navigation import DOM

import test_coverage


def example(root, tag, codec="alac", fps=20):
    path = root/(tag+".mp4")
    color, tone, seconds = ("red", 700, 1) if tag == "SECRET1" else ("green", 990, 2)
    graph = (f"color=black:s=96x64:r={fps}:d=1,drawbox=x=9:y=8:w=3:h=3:color=white:t=fill:"
             f"enable='eq(n,8)'[intro];color={color}:s=96x64:r={fps}:d={seconds}[tail];"
             "[intro][tail]concat=n=2:v=1:a=0[v];"
             "sine=f=300:r=48000:d=1[one];"
             f"sine=f={tone}:r=48000:d={seconds}[two];[one][two]concat=n=2:v=0:a=1[a]")
    subprocess.run(["ffmpeg","-nostdin","-v","error","-filter_complex",graph,
                    "-map","[v]","-map","[a]","-r",str(fps),"-c:v","libx264","-qp","0",
                    "-c:a",codec,"-metadata","title="+tag,str(path)],check=True,timeout=30)
    sub = path.with_suffix(".srt")
    sub.write_text("1\n00:00:00,100 --> 00:00:00,600\n</script> факт\n\n"
                   "2\n00:00:00,100 --> 00:00:01,000\nповтор\n\n"
                   "3\n00:00:00,800 --> 00:00:01,100\n"+tag+
                   "\n\n4\n00:00:01,000 --> 00:00:01,500\n"+tag,encoding="utf8")
    return path, sub


class Action(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="Контекст ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_pair(self):
        copies = []
        for tag in ("SECRET1","SECRET2"):
            path, sub = example(self.root,tag)
            original = fingerprint(path)
            full = build(path,self.root,captions=sub,clock="video")
            before = manifest(full)
            self.assertIn(tag,(full/"A/index.html").read_text(encoding="utf8"))
            ready, sha = export(path,self.root,100,300,600,1000,sub)
            receipt = verify_action(ready,sha)
            self.assertEqual(receipt["source_rows"],[1,2])
            self.assertEqual(manifest(full),before)
            self.assertEqual(fingerprint(path),original)
            folder = ready/"single"
            copies.append(manifest(folder))
            self.assertEqual(len(copies[-1]),20)
            for file in folder.iterdir():
                for needle in (tag,original,fingerprint(sub)):
                    self.assertNotIn(needle.encode(),file.read_bytes())
            rgb = decoded(path,"-an","-fps_mode","passthrough","-pix_fmt","rgb24","-f","rawvideo")
            frames = subprocess.check_output(["ffmpeg","-v","error","-i",str(folder/"%d.png"),
                       "-pix_fmt","rgb24","-f","rawvideo","-"],timeout=30)
            stride = 96*64*3
            self.assertEqual(frames,rgb[2*stride:20*stride])
            self.assertNotEqual(frames[:stride],frames[6*stride:7*stride])
            pcm = decoded(path,"-vn","-f","s16le")
            with wave.open(str(folder/"track.wav")) as wav:
                self.assertEqual(wav.readframes(50000),pcm[9600:96000])
            (folder/"junk").write_bytes(b"leak")
            with self.assertRaisesRegex(IntakeError,"action_changed"):
                verify_action(ready,sha)
        self.assertEqual(*copies)

    def test_fast_and_edges(self):
        path, sub = example(self.root,"SECRET1",fps=100)
        ready, sha = export(path,self.root,11,20,900,999,sub)
        self.assertEqual(verify_action(ready,sha)["frames"],98)
        with self.assertRaisesRegex(IntakeError,"outside_video"):
            export(path,self.root,0,20,500,4000)
        with self.assertRaisesRegex(IntakeError,"window_too_large"):
            export(path,self.root,0,20,500,1000,budget=1)
        with self.assertRaisesRegex(IntakeError,"window_ms"):
            export(path,self.root,0,20,500,499)
        tsv=self.root/"file.tsv"
        tsv.write_bytes(b"SECRET1")
        with self.assertRaises(IntakeError):
            export(path,self.root,0,20,500,1000,tsv)

    def test_aac(self):
        copies = []
        for tag in ("SECRET1","SECRET2"):
            path, sub = example(self.root,tag,"aac")
            ready, sha = export(path,self.root,0,300,600,1000,sub)
            receipt = verify_action(ready,sha)
            self.assertNotIn("track.wav",receipt["files"])
            copies.append(receipt["files"])
        self.assertEqual(*copies)

    def test_hold(self):
        copies = []
        for jump in (4, 11):
            path = self.root/f"hold{jump}.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-f","lavfi","-i",
                            "testsrc2=s=96x64:r=10:d=2","-vf",f"setpts=PTS+gte(N\\,8)*{jump}",
                            "-fps_mode","vfr","-c:v","libx264","-qp","0","-bf","0","-use_editlist","0",str(path)],
                           check=True,timeout=30)
            ready, sha = export(path,self.root,0,300,600,1000)
            receipt = verify_action(ready,sha)
            self.assertEqual(receipt["frames"],8)
            copies.append(receipt["files"])
        self.assertEqual(*copies)

    def test_silent_webm(self):
        from pilot import fixture
        path = fixture(self.root,"edge.webm")
        ready, sha = export(path,self.root,0,300,600,1000)
        self.assertEqual(verify_action(ready,sha)["frames"],10)

    @unittest.skipUnless(shutil.which("node"),"Node required")
    def test_navigation(self):
        path, sub = example(self.root,"SECRET1")
        ready, sha = export(path,self.root,0,300,600,1000,sub)
        html=(ready/"single/index.html").read_text(encoding="utf8")
        data=html.split('type="application/json">')[1].split("</script>")[0]
        script=html.split("<script>")[1].split("</script>")[0]
        setup=DOM+'document.getElementById("data").textContent='+json.dumps(data)+';\n'+"""
document.getElementById("query").value="";
document.getElementById("rows").replaceChildren=function(){this.children=[]};
"""
        checks="""
assert.equal(el("rows").children.length,2);
el("query").value="SECRET";el("query").oninput();assert.equal(el("rows").children.length,0);
el("focus").onclick();assert.equal(t,300);assert.equal(img.src,"6.png");
jump(1001);assert.equal(t,1000);assert.ok(img.hidden);
el("prev").onclick();assert.equal(t,950);el("next").onclick();assert.equal(t,1000);
assert.equal(el("words").textContent,"");
"""
        subprocess.run(["node","-"],input=(setup+script+checks).encode(),check=True,timeout=15)
        test_coverage.Coverage().run_page("""
show(3.5);const savedHere=snapshot();
click("nextPart");assert.equal(snapshot(),savedHere);
click("firstPart");assert.equal(target,3);assert.deepEqual(book,{});
assert.deepEqual(gaps(page()).screen,[[3,5]]);
assert.deepEqual(gaps(page()).sound,[[3,5]]);
assert.deepEqual(gaps(page()).text,[[0,2]]);
""")

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_full_route(self):
        from test_journal import js
        path = self.root/"long.mp4"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                        "color=s=64x64:d=125:r=1","-c:v","libx264","-qp","0",str(path)],
                       check=True,timeout=30)
        ready=build(path,self.root)
        js(ready/"A/index.html","""
assert.equal(parts,3);
for(const [id,expectedTime] of [["nextPart",60],["nextPart",120],["nextPart",120],
                                ["backPart",60],["firstPart",0]]){
 el(id).onclick();assert.equal(target,expectedTime);
 assert.deepEqual(gaps(page()).screen,[[0,125]]);
 assert.deepEqual(book,{});
}
""")
