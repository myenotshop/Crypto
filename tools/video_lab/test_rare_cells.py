from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import unittest

from review import build
from test_change_history import exports, run_pair


def moving(root):
    raw = bytearray()
    for i in range(120):
        frame = bytearray([55])*(160*96)
        if i >= 62:
            frame[9*160+6:9*160+32]=bytes([68])*26
        if i >= 93:
            for y in range(30,44):
                frame[y*160+85:y*160+111]=bytes([93])*26
        frame[80*160+120+i%33]=235
        raw.extend(frame)
    path = root/'move.webm'
    subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-f','rawvideo','-s','160x96',
                    '-pix_fmt','gray','-r','24','-i','-','-c:v','libvpx-vp9','-lossless','1',str(path)],
                   input=raw,check=True,timeout=30)
    return path


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class RareCells(unittest.TestCase):
    def test_cursor(self):
        for threshold in (1, 24):
            with self.subTest(threshold=threshold), TemporaryDirectory() as tmp:
                root = Path(tmp)
                ready = build(moving(root),root,threshold=threshold,budget=0)
                pair = exports(ready)
                for side in "AB":
                    log = [json.loads(r) for r in (ready/side/"screen/frames.jsonl").read_text().splitlines()]
                    self.assertEqual(log[62]["hits"],[0,15] if threshold == 1 else [15])
                    self.assertEqual(log[93]["hits"],[6,15])
                run_pair(pair, r"""
const rare=field("byRare"),peak=field("byPeak"),filter=field("allChanges");
const ids=()=>[...rows().matchAll(/№(\d+) /g)].map(m=>Number(m[1]));
const order=x=>{assert.equal(x.disabled,false);x.checked=true;x.onchange()};
const c=pair.A.changes,raw=json(first),low=c.threshold===1;
const front=low?[62,93]:[93],seq=Array.from({length:119},(_,i)=>i+1);
order(peak);assert.deepEqual(ids(),seq.slice(0,40));
order(rare);assert.equal(peak.checked,false);
assert.match(rows(),/минимум у ячеек 6 · срабатываний 1 из 119/);
const seen=ids();
while(!field("changeNext").disabled){field("changeNext").onclick();seen.push(...ids())}
assert.deepEqual(seen,[...front,...seq.filter(i=>!front.includes(i))]);
filter.checked=true;filter.onchange();
assert.match(rows(),/из 119/);assert.ok(ids().includes(1)&&!ids().includes(24));
assert.deepEqual(ids().slice(0,front.length),front);
field("changeTime").value=String(c.entries[61][1]);field("changeJump").onclick();
assert.equal(rare.checked,false);assert.match(rows(),/→ Кадр №62 /);
filter.checked=false;filter.onchange();order(rare);order(peak);
assert.equal(rare.checked,false);assert.equal(json(first),raw);
const old=structuredClone(pair);
for(const x of Object.values(old))delete x.changes.cellPeaks;
display(advance(old));order(rare);assert.deepEqual(ids().slice(0,front.length),front);
if(!low)assert.match(rows(),/сила неизвестна/);
delete old.B.changes.details;
display(advance(old));assert.equal(rare.disabled,true);assert.equal(rare.checked,false);
""")
