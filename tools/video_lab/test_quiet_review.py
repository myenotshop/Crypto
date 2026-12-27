"""V17. Local synthetic audio only. Run with python -m unittest test_quiet_review."""
from array import array
import math
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import unittest
import wave

from speech import prepare


def sample(folder, mode, codec="alac", length=2.013):
    root = Path(folder)
    rng = random.Random(1717)
    pcm = array("h")
    for i in range(round(length*48000)):
        t = i/48000
        common = round(2300*math.sin(2*math.pi*490*t)) + rng.randrange(-700,701)
        tone = round(130*math.sin(2*math.pi*1500*t))
        left = right = common
        if mode == "center":
            left = right = common + tone
        elif mode == "tail" and t >= 2 or mode == "long" or mode == "short" and .5 <= t < .7:
            left += tone
        elif mode == "weak":
            left += tone//10
        pcm.append(left)
        if mode != "mono":
            pcm.append(right)
    path = root/"input.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1 if mode=="mono" else 2, 2, 48000, 0, "NONE", ""))
        wav.writeframes(pcm.tobytes())
    movie = root/"sample.mp4"
    subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-f","lavfi","-i",
                    f"color=s=80x64:r=10:d={length}", "-i",str(path),"-c:v","libx264",
                    "-c:a",codec,*(["-b:a","48k"] if codec=="aac" else []),str(movie)],check=True)
    return prepare(movie,root)


def measure(mode, codec="alac", length=2.013):
    with tempfile.TemporaryDirectory() as folder:
        root, result = sample(folder,mode,codec,length)
        sound = result["sound"]
        assert not result["media"]["audio_checked"]
        primary = sum(b-a for a,b in sound["separate_review"])
        if mode=="mono":
            return primary, None
        with wave.open(str(root/"left.wav")) as l, wave.open(str(root/"right.wav")) as r:
            levels = []
            for pos in range(0,l.getnframes(),800):
                x,y = (array("h",w.readframes(800)) for w in (l,r))
                assert len(x)==len(y)>0
                levels.append((math.sqrt(sum((a-b)**2 for a,b in zip(x,y))/len(x))/2,len(x)))
        # Independent comparison only. Median on a centred, clipped 20 s window.
        hits = [v>=max(4,2*statistics.median(q for q,n in levels[max(0,i-200):i+200]))
                for i,(v,n) in enumerate(levels)]
        return primary, sum(n for i,(v,n) in enumerate(levels) if hits[i] and
                            (i>0 and hits[i-1] or i+1<len(hits) and hits[i+1]))/16000


class Quiet(unittest.TestCase):
    def test_limits(self):
        for mode in ("center","mono","weak","same"):
            with self.subTest(mode=mode):
                self.assertEqual(measure(mode)[0],0)
        self.assertAlmostEqual(measure("tail")[0],.013,places=4)
        self.assertAlmostEqual(measure("short")[0],.2,places=4)
        self.assertGreater(measure("long")[0],2)


if __name__=="__main__":
    for case in ("same","mono","center","weak","tail","short","long"):
        print(case,measure(case))
    print("AAC 48",measure("same","aac",12))
