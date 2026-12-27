"""Compare the exported cell values to the full local log, including a slow ramp."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from review import build
from test_change_history import exports, run_pair
from test_regions import scene
from test_journal import js


@unittest.skipUnless(shutil.which("node"), "Node required")
class Strength(unittest.TestCase):
    def test_ramp(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ready = build(scene(root, "webm", False), root, threshold=30, budget=0)
            rows = [json.loads(line) for line in (ready/"A/screen/frames.jsonl").read_text().splitlines()]
            pair = exports(ready)
            data = pair["A"]["changes"]
            expected = []
            for (i, _, _), code in zip(data["entries"], data["cellPeaks"], strict=True):
                row = rows[i]
                values = [v for k, step, area, ref in row["cells"] if k in row["hits"] for v in (step, ref)]
                self.assertEqual(bytes(values).hex(), code)
                expected.append((i, max(values), row["peak_rgb"]))
            self.assertTrue(any(power >= 30 > peak for _, power, peak in expected))
            order = [i for i, _, _ in sorted(expected, key=lambda x: -x[1])]
            print("frame, strength, global", expected)
            js(ready/"A/index.html", """
assert.equal(hitPower([0,0,0,[0],null,null,17,"0118"]),24);
""")
            run_pair(pair, "const expected="+json.dumps(order)+";"+r"""
const rank=field("byPeak");
function sort(){assert.equal(rank.disabled,false);rank.checked=true;rank.onchange()}
const ids=()=>[...rows().matchAll(/№(\d+) /g)].map(m=>Number(m[1]));
sort();assert.deepEqual(ids(),expected);assert.match(rows(),/шаг\/от опоры/);
const p=structuredClone(pair);
for(const x of [p.A,p.B]){
 x.changes={count:3,threshold:24,entries:[[1,.1,0],[2,.2,0],[3,.3,0]],
  details:[[1,17],[2,24],[9,16]],cellPeaks:["0118","1818","051a1018"]};
}
const before=json(p),state=advance(p);
display(state);sort();
assert.deepEqual(ids(),[3,1,2]);
assert.match(rows(),/сила 26 .*0=5\/26, 3=16\/24/);
assert.match(rows(),/всего кадра 17 .*сила 24 .*0=1\/24/);
assert.equal(json(p),before);
for(const bad of ["0117","0018","1218","zzzz","01180118",null,"0119"]){
 const q=structuredClone(p);q.B.changes.cellPeaks[0]=bad;
 assert.throws(()=>advance(q));
}
const old=structuredClone(p);delete old.B.changes.cellPeaks;
display(advance(old));assert.equal(rank.disabled,true);assert.match(rows(),/сила неизвестна/);
assert.throws(()=>advance(old,state));
delete old.A.changes.cellPeaks;
display(advance(old));assert.equal(rank.disabled,true);
display(advance(p,advance(old)));sort();assert.deepEqual(ids(),[3,1,2]);
""")
