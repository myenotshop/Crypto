"""Keep spacing, sample duration and real gaps distinct through a round trip."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from test_break_limits import scene
from test_change_history import exports, run_pair
from test_journal import js


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class PossiblePauses(unittest.TestCase):
    def test_roundtrip(self):
        for codec in ("avc", "vp9"):
            with self.subTest(codec=codec), TemporaryDirectory() as tmp:
                root=scene(Path(tmp),codec)
                pair=exports(root)
                for x in pair.values():
                    c=x["changes"]
                    # One transition can be both a gap and an unusual step.
                    self.assertEqual({r[1] for r in c["breaks"]+c["suspects"]}, {9.8,11.9,14.2})
                    self.assertEqual(len({r[0] for r in c["suspects"]}),len(c["suspects"]))
                    self.assertEqual(len({r[0] for r in c["breaks"]}),len(c["breaks"]))
                    if codec=="avc":
                        self.assertEqual(c["suspects"],[[.7,9.8,"hold"],[9.8,11.9,"hold"],[14,14.2,"stretch"]])
                run_pair(pair,r"""
const r=()=>field("riskRange").textContent;
if(pair.A.changes.suspects.length===3){
 const old=json(first);
 assert.match(r(),/0.7–9.8/);
 field("riskNext").onclick();assert.match(r(),/9.8–11.9/);
 field("riskNext").onclick();assert.match(r(),/14–14.2/);
 field("riskContext").onclick();assert.match(field("changeResult").textContent,/Интервал 3/);
 field("riskLongest").onclick();assert.match(r(),/0.7–9.8/);
 assert.equal(json(first),old);
 later();assert.match(r(),/0.7–9.8/);
 const p=structuredClone(pair);
 p.A.changes.suspects.pop();assert.throws(()=>advance(p));
 delete p.A.changes.suspects;
 assert.throws(()=>advance(p,first));
 display(advance(p));assert.match(field("riskInfo").textContent,/неизвестно/);
 assert.equal(r(),"");assert.equal(field("riskContext").onclick,null);
 for(const bad of [[[1,1,"hold"]],[[1,2,"bad"]],[[3,4,"stretch"],[1,2,"hold"]]]){
  for(const x of Object.values(p))x.changes.suspects=bad;
  assert.throws(()=>advance(p));
 }
}
""")
                js(root/"A"/"index.html","""
const rows=times=>times.map((t,i)=>[t,i,"identical",[],i?"unknown":null,null]);
assert.deepEqual(possiblePauses(rows([0,1,2,3,4])),[]);
assert.deepEqual(possiblePauses(rows([0,1,2,3.5,4.5])),[]);
assert.deepEqual(possiblePauses(rows([0,1,2,6,7,9,10])),[[2,6,"spacing"],[7,9,"spacing"]]);
const many=rows(Array.from({length:600004},(_,i)=>i+Math.floor(i/3)));
assert.equal(possiblePauses(many.slice(0,600001)).length,200000);
assert.equal(possiblePauses(many),undefined);
const large={notes:["x".repeat(31999900)],changes:{breaks:[[1,2]],suspects:Array(10).fill([3,4,"hold"])}};
assert.ok(JSON.stringify(large).length>32000000);
const raw=fitDeclaration(large);
assert.ok(raw.length<=32000000);
const reduced=JSON.parse(raw);
assert.equal(reduced.changes.suspects,undefined);
assert.deepEqual(reduced.changes.breaks,[[1,2]]);
assert.deepEqual(reduced.notes,large.notes);
""")
