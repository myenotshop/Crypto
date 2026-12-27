"""Synthetic V18 pilot. No external media or models."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import wave

from media import IntakeError, fingerprint
from review import build
from verify import verify
from speech import prepare


def fixture(root):
    movie = root / "tracks.mp4"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-n",
                    "-f","lavfi","-i","color=s=80x64:r=10:d=1.5",
                    "-itsoffset","0.25","-f","lavfi","-i","anullsrc=r=48000:cl=mono:d=0.713",
                    "-f","lavfi","-i","aevalsrc=0.1*sin(2*PI*810*t)|0:s=48000:d=2.017",
                    "-map","0:v","-map","1:a","-map","2:a","-c:v","libx264","-c:a","alac",
                    str(movie)],check=True)
    return movie


class Multi(unittest.TestCase):
    def test_clocks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            movie = fixture(root)
            ready = build(movie,root)
            verify(ready,movie)
            speech = ready/"A/speech"
            result = json.loads((speech/"result.json").read_bytes())
            self.assertFalse(result["media"]["audio_checked"])
            self.assertIsNone(result["sound"])
            tracks = result["audio_tracks"]
            self.assertEqual([t["index"] for t in tracks],[1,2])
            self.assertNotEqual(tracks[0]["review_id"],tracks[1]["review_id"])
            self.assertEqual(tracks[0]["sound"]["separate_review"],[])
            self.assertTrue(tracks[1]["sound"]["separate_review"])
            for item,start,length in zip(tracks,[.25,0],[.713,2.017]):
                self.assertAlmostEqual(item["offset_s"],start,places=5)
                self.assertAlmostEqual(item["sound"]["origin_pts_s"],start,places=5)
                self.assertAlmostEqual(item["audio_review"][-1]["to_pts_s"],start+length,places=5)
                self.assertFalse(item["audio_checked"])
                wav = speech/f"audio-{item['index']}"/"sound.wav"
                self.assertEqual(fingerprint(wav),item["sound"]["sha256"])
                with wave.open(str(wav)) as w:
                    self.assertEqual(w.getnframes(),round(length*16000))
                    self.assertEqual(any(w.readframes(w.getnframes())),item["index"]==2)
            self.assertEqual(fingerprint(movie),fingerprint(ready/"B/lesson.mp4"))
            (ready/"B/speech/audio-2/right.wav").unlink()
            with self.assertRaisesRegex(IntakeError,"changed_B"):
                verify(ready,movie)
            with self.assertRaisesRegex(IntakeError,"без текста"):
                prepare(movie,root,model="unused")

    def test_gap(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            movie = root/"gap.webm"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-f","lavfi","-i",
                            "color=s=80x64:r=10:d=2","-f","lavfi","-i","sine=f=660:r=48000:d=2",
                            "-map","0:v","-map","1:a","-map","1:a","-filter:a:1",
                            "aselect='not(between(t,0.7,1.1))'","-c:v","libvpx","-c:a","libopus",
                            str(movie)],check=True)
            _, result = prepare(movie,root)
            first,second = result["audio_tracks"]
            self.assertFalse(first["sound"]["gap_fill_requested"])
            self.assertTrue(second["sound"]["gap_fill_requested"])
            gap = next(r for r in second["sound"]["gaps"] if r["kind"]=="gap")
            self.assertLess(gap["from_s"],.8)
            self.assertGreater(gap["to_s"],1.05)
            self.assertFalse(second["audio_checked"])
