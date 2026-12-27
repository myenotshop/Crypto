"""Own discontinuous fixture, measured against scheduled gaps and byte changes."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from review import build
from test_journal import js


@unittest.skipUnless(all(map(shutil.which, ("node", "ffmpeg", "ffprobe"))), "video tools")
class Limits(unittest.TestCase):
    def test_timing(self):
        with tempfile.TemporaryDirectory() as tmp:
            for still in (False, True):
                src = Path(tmp) / f"clock-{still}.webm"
                frames = bytearray()
                for i in range(31):
                    data = bytearray([63, 28, 99]) * 64 * 48
                    if not still:
                        data[-2] += 3 * (4 <= i < 24)
                    frames.extend(data)
                clock = "setts=pts=PTS" + "".join(
                    f"+{extra}*gte(N\\,{i})"
                    for i, extra in [(2, 10), (7, 2), (9, 731), (18, 1), (28, 89)])
                subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-s", "64x48",
                                "-pix_fmt", "rgb24", "-framerate", "10", "-i", "-", "-bsf:v", clock,
                                "-c:v", "libvpx-vp9", "-lossless", "1",
                                "-pix_fmt", "gbrp", str(src)], input=frames, timeout=20, check=True)
                root = build(src, Path(tmp), budget=0, threshold=8)
                for side in "AB":
                    page = root / side / "index.html"
                    js(page, COMMON + (STILL if still else MOVING), side=side)


COMMON = """
assert.deepEqual(rgbIndex(f).risks,[2,7,9,18,28]);
assert.match(el("rgbCount").textContent,/разрывов 5.*№9.*73[.]1 с/);
"""
STILL = """
assert.ok(el("rgbForward").disabled);
assert.match(el("rgbCount").textContent,/0 из 30/);
"""
MOVING = """
assert.deepEqual([...rgbIndex(f).steps],[4,24]);
for(const i of [4,24])assert.match(weakCells(f[i]),/ячейки 15$/);
const move=dir=>{el("rgb"+dir).onclick();return el("rgbInfo").textContent};
assert.match(move("Forward"),/разрыв перед №2/);
assert.match(move("Forward"),/разрывов 3.*№9.*73[.]1 с/);
assert.match(move("Forward"),/разрыв перед №28.*8[.]9 с/);
assert.equal(current,24);
assert.match(move("Back"),/разрывов 3.*№9.*73[.]1 с/);
assert.match(move("Back"),/разрыв перед №2/);
assert.equal(current,4);
const mixed=f.map(row=>row.slice());
mixed[7][4]="unknown";mixed[9][4]="overlap";
const msg=rgbRisk(mixed,rgbIndex(mixed).risks,[6,8,10],4,24);
for(const word of ["неизвестная граница перед №7","наложение перед №9",
                   "разрыв перед №18","перерывов 3"])assert.ok(msg.includes(word),msg);
"""
