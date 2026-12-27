"""Generated chart with fixed, roaming or overlapping activity."""
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from review import build
from test_change_history import exports, run_pair


def chart(root, mode, start=100, count=240):
    pixels = bytearray()
    for i in range(count):
        image = bytearray([55]) * (160 * 96)
        cell = 7*i % 16 if mode == "tour" else 5
        if mode == "visits" and 12 <= i < 92 and i % 8 < 4:
            cell = (1, 2, 3, 4, 6, 7, 8, 9, 10, 11)[(i-12)//8]
        if i >= start:
            length = min(30, 1+(i-start)//2) if mode == "visits" else 30
            pos = 160*20 + 4 + (160*24+40 if mode == "same" else 0)
            image[pos:pos+length] = bytes([68])*length
        x, y = 40*(cell%4)+3+7*i%31, 24*(cell//4)+4+3*(i%5)
        for row in (y, y+1):
            image[160*row+x:160*row+x+2] = bytes([235])*2
        pixels.extend(image)
    path = root / "chart.webm"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
                    "-pix_fmt", "gray", "-s", "160x96", "-r", "24", "-i", "-",
                    "-c:v", "libvpx-vp9", "-lossless", "1", str(path)],
                   input=pixels, check=True, timeout=30)
    return path


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class WarningTest(unittest.TestCase):
    def test_frequency(self):
        for mode in ("tour", "same", "fixed", "visits"):
            with self.subTest(mode=mode), TemporaryDirectory() as tmp:
                root = Path(tmp)
                ready = build(chart(root, mode), root, threshold=1, budget=0)
                pair = exports(ready)
                for side in "AB":
                    log = (ready/side/"screen/frames.jsonl").read_text().splitlines()
                    self.assertEqual(len(log), 240)
                    self.assertEqual([j for j,r in enumerate(log) if json.loads(r)["hits"]], list(range(1,240)))
                run_pair(pair, 'const mode='+json.dumps(mode)+';'+r"""
const rare=field("byRare"),original=json(first);
rare.checked=true;rare.onchange();
const seen=[];
do {
 if(seen.length)field("changeNext").onclick();
 seen.push(...Array.from(rows().matchAll(/№(\d+) /g),m=>Number(m[1])));
} while(!field("changeNext").disabled);
console.log(mode,seen.indexOf(100)+1,info());
assert.deepEqual([...seen].sort((a,b)=>a-b),Array.from({length:239},(_,i)=>i+1));
assert.equal(json(first),original);
if(mode==="tour")assert.match(info(),/близки/);
if(mode==="same")assert.match(info(),/одинаков/);
if(mode==="fixed"){assert.equal(seen[0],100);assert.doesNotMatch(info(),/близки|одинаков/)}
rare.checked=false;rare.onchange();
assert.doesNotMatch(info(),/близки|одинаков/);
""")
