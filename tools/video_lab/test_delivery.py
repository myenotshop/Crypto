"""Local delivery regressions. All inputs created in a private temporary directory."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import Mock
import wave
from array import array

from media import IntakeError, fingerprint
from own import plan
from reopen import reopen
from review import build
from speech import prepare
from test_journal import js
from verify import verify


def sample(root, phase, ext="mp4"):
    source = root/("Проверка & 100%!."+ext)
    text = root/"internal.srt"
    text.write_text("1\n00:00:00,200 --> 00:00:00,700\nИсправляю\n", encoding="utf8")
    tone = "0.4*sin(2*PI*615*t)"
    second = "if(between(t,0.4,0.7),"+str(phase)+",1)*"+tone
    args = ["ffmpeg","-nostdin","-v","error","-n","-f","lavfi","-i",
            "color=blue:s=96x64:d=1:r=10","-f","lavfi","-i",
            "aevalsrc='"+tone+"|"+second+"':s=48000:d=1:c=stereo"]
    if ext == "mp4":
        args += ["-i",str(text),"-c:s","mov_text","-c:a","aac","-c:v","libx264"]
    else:
        args += ["-c:a","libopus","-c:v","libvpx-vp9"]
    subprocess.run([*args,str(source)],check=True,timeout=20)
    return source


def peak(path):
    with wave.open(str(path)) as w:
        w.setpos(8000)
        return max(map(abs,array("h",w.readframes(1600))))


class Delivery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_mixed(self):
        movie = sample(self.root,-1)
        ready = build(movie,self.root)
        verify(ready,movie)
        a = ready/"A"
        data = json.loads((a/"speech/result.json").read_bytes())
        self.assertLess(peak(a/"speech/sound.wav"),100)
        self.assertIn("mix_loss",data["media"]["flags"])
        for side in ("left","right"):
            self.assertGreater(peak(a/("speech/"+side+".wav")),10000)
        self.assertIn("unprocessed_streams",data["media"]["flags"])
        ui = Mock()
        ui.file.return_value = movie
        ui.choice.return_value = "none"
        self.assertIn("необработанные",plan(ui)[3])
        if shutil.which("node"):
            js(a/"index.html", """
assert.match(el("sound").textContent,/канал/);
assert.match(el("gate").textContent,/необработанные/);
assert.equal(validMark(["Звук",0.5,0.6]),false);
el("begin").value="0.5";el("finish").value="0.6";el("markAudio").onclick();
assert.equal(marks.length,0);assert.match(el("markStatus").textContent,/потеря звука/);
assert.equal(validMark(["Звук",0.1,0.2]),true);
""")

    def test_asr_guard(self):
        folder, data = prepare(sample(self.root,-0.85,"webm"),self.root,
                               model="missing.bin",cli="missing.exe")
        self.assertEqual(data["asr"],"mix_loss")
        self.assertGreater(peak(folder/"left.wav"),9000)

    def test_normal(self):
        folder, data = prepare(sample(self.root,1),self.root)
        self.assertGreater(peak(folder/"sound.wav"),10000)
        self.assertNotIn("mix_loss",data["media"]["flags"])

    def test_extra(self):
        src = sample(self.root,1)
        ready = build(src,self.root)
        for path in (ready/"journal.json", ready/"B/чужая оценка"):
            with self.subTest(path=path.name):
                if path.suffix:
                    path.write_bytes(b"notes")
                else:
                    path.mkdir()
                with self.assertRaises(IntakeError):
                    verify(ready,src)
                path.unlink() if path.is_file() else path.rmdir()

    def test_separate(self):
        src = sample(self.root,1)
        ready = build(src,self.root)
        for side in "AB":
            dest = self.root/side/"single"
            shutil.copytree(ready/side,dest/side)
            receipt = dest/"receipt.json"
            shutil.copyfile(ready/receipt.name,receipt)
            ui, launch = Mock(), Mock()
            ui.file.return_value = receipt
            ui.stamp.return_value = fingerprint(ready/"receipt.json")
            self.assertEqual(reopen(ui,launch),dest/side/"index.html")
            launch.assert_called_once()
            launch.reset_mock()
            for bad in (receipt,dest/side/"lesson.mp4",dest/side/"screen/frames.jsonl"):
                original = bad.read_bytes()
                bad.write_bytes(original[:len(original)//2])
                with self.assertRaises(IntakeError):
                    reopen(ui,launch)
                launch.assert_not_called()
                bad.write_bytes(original)

    def test_irregular_webm(self):
        first = self.root/"first.webm"
        second = self.root/"second.webm"
        def encode(*args):
            subprocess.run(["ffmpeg","-nostdin","-v","error","-n",*args],
                           check=True,timeout=30)
        encode("-f","lavfi","-i","testsrc2=s=96x64:d=1:r=10","-c:v","libvpx-vp9",str(first))
        encode("-i",str(first),"-c","copy","-bsf:v",
               r"setts=pts=PTS-75*eq(N\,5):dts=DTS-75*eq(N\,5)",str(second))
        ready = build(second,self.root)
        verify(ready,second)
        lines = (ready/"B/screen/frames.jsonl").read_bytes().splitlines()
        self.assertEqual([json.loads(line)["pts"] for line in lines],
                         [0,100,200,300,400,425,600,700,800,900])
