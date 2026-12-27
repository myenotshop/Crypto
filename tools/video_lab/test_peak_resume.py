"""Projection under byte pressure must not erase or silently rewrite history."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from review import build
from test_change_history import exports, run_pair, sample


@unittest.skipUnless(shutil.which("node"), "Node required")
class Resume(unittest.TestCase):
    def test_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ready = build(sample(root), root, budget=0)
            pair = exports(ready)
            # Force only the first size check to fail in disposable test pages.
            for side in "AB":
                page = ready/side/"index.html"
                src = page.read_text(encoding="utf8")
                page.write_text(src.replace("encode(raw).length<=32000000",
                                            "encode(raw).length<=0"), encoding="utf8")
            compact = exports(ready)
            for side in "AB":
                self.assertEqual(compact[side]["changes"]["peaksSource"], "size")
                self.assertNotIn("cellPeaks", compact[side]["changes"])
                # Two page runs generate independent note UUIDs. Replay only the index.
                compact[side] = dict(pair[side], changes=compact[side]["changes"])
            run_pair(pair, "const compact="+json.dumps(compact)+";"+r"""
display(advance(compact));assert.match(info(),/32 МБ/);
for(const sides of ["A","B","AB"]){
 const p=structuredClone(pair);
 for(const s of sides)p[s]=compact[s];
 const raw=json(p),orig=json(first);
 const next=advance(p,first);
 assert.equal(json(p),raw);assert.equal(json(first),orig);
 assert.deepEqual(next.first,first.first);
 display(next);assert.match(info(),/прежней сверки/);
 const saved=JSON.parse(json(next));inspectPair(saved.pair);
 assert.deepEqual(advance(p,saved),saved);
 assert.deepEqual(advance(pair,saved),first);
 assert.throws(()=>advance(saved.pair));
 for(const mutate of [x=>delete x.peaksSource,x=>x.peaksSource="?",x=>x.details[0][0]=2,
  x=>x.entries.reverse(),x=>x.threshold=9,x=>x.cellPeaks=pair.A.changes.cellPeaks]){
   const q=structuredClone(p);
   for(const s of sides)mutate(q[s].changes);
   assert.throws(()=>advance(q,first));
 }
}
// If B first supplies values only on resume, compare them with A's carried values.
const prior=advance({A:pair.A,B:compact.B});
const conflict=structuredClone({A:compact.A,B:pair.B});
conflict.B.changes.cellPeaks[1]="0101"+conflict.B.changes.cellPeaks[1].slice(4);
assert.throws(()=>advance(conflict,prior));
""")
