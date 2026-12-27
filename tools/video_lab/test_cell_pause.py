"""Rank by intervening transitions in the original index, independent of annotations."""
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from review import build
from test_change_history import exports, run_pair, sample
from test_rare_warning import chart


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class CellPause(unittest.TestCase):
    def test_motion(self):
        for mode, level in [("visits",1), ("visits",24), ("same",1), ("tour",1)]:
            with self.subTest(mode=mode, level=level), TemporaryDirectory() as tmp:
                root = Path(tmp)
                ready = build(chart(root,mode),root,threshold=level,budget=0)
                pair = exports(ready)
                expected = []
                for side in "AB":
                    log = (ready/side/"screen/frames.jsonl").read_text().splitlines()
                    hits = [json.loads(line)["hits"] for line in log]
                    ranks = {}
                    for i,cells in enumerate(hits[1:],1):
                        if cells:
                            ranks[i] = max(i-1-next((j for j in range(i-1,0,-1) if k in hits[j]),0)
                                           for k in cells)
                    order = sorted(ranks,key=lambda i:(-ranks[i],i))
                    if expected:
                        self.assertEqual(order,expected)
                    expected = order
                print(mode,level,len(expected),expected.index(100)+1)
                if mode == "visits" and level == 1:
                    self.assertLessEqual(expected.index(100),9)
                elif mode == "visits":
                    self.assertNotIn(0,hits[100])
                run_pair(pair, "const expected="+json.dumps(expected)+";"+r"""
const pause=field("byPause"),peak=field("byPeak"),rare=field("byRare"),filter=field("allChanges");
const ids=()=>Array.from(rows().matchAll(/№(\d+) /g),m=>Number(m[1]));
function collect(){
 const seen=ids();
 while(!field("changeNext").disabled){field("changeNext").onclick();seen.push(...ids())}
 return seen;
}
function choose(x){assert.equal(x.disabled,false);x.checked=true;x.onchange()}
const before=json(first);
choose(peak);choose(pause);assert.equal(peak.checked,false);
assert.deepEqual(collect(),expected);
filter.checked=true;filter.onchange();
assert.deepEqual(collect(),expected.filter(i=>i!==24));
filter.checked=false;filter.onchange();
choose(rare);assert.equal(pause.checked,false);
choose(pause);assert.equal(rare.checked,false);
field("changeTime").value=String(pair.A.changes.entries[99][1]);field("changeJump").onclick();
assert.equal(pause.checked,false);assert.match(rows(),/→ Кадр №100 /);
assert.equal(json(first),before);
later();choose(pause);assert.deepEqual(collect(),expected);
""")

    def test_sparse(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            pair=exports(build(sample(root),root,budget=0))
            run_pair(pair,r"""
const order=field("byPause"),filter=field("allChanges");
function select(){order.checked=true;order.onchange()}
for(const x of Object.values(pair)){
 x.scale[3]=2**33;
 x.changes={threshold:1,count:4,entries:[[2,0,0],[11,1,0],[20,2,0],[2**32+21,3,0]],
  details:[[1,2],[1,2],[32769,2],[32769,2]]};
}
display(advance(pair));select();
const lines=rows().split("\n");
assert.match(lines[0],/переходов без срабатывания 4294967296 · максимум у ячеек 0, 15 ·/);
assert.match(lines[1],/№20 .*без срабатывания 19 · максимум у ячеек 15 ·/);
assert.match(lines[2],/№11 .*без срабатывания 8 ·/);
filter.checked=true;filter.onchange();
assert.deepEqual(rows().split("\n"),lines.slice(0,2));
delete pair.A.changes.details;
display(advance(pair));assert.equal(order.disabled,true);assert.equal(order.checked,false);
delete pair.B.changes;
display(advance(pair));assert.equal(order.onchange,null);
""")
