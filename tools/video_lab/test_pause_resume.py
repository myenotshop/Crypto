"""Pause history survives byte pressure without accepting silent deletion."""
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from test_break_limits import scene
from test_change_history import exports, run_pair
from test_journal import js


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class PauseResume(unittest.TestCase):
    def test_resume(self):
        with TemporaryDirectory() as tmp:
            folder = scene(Path(tmp), "avc")
            pair = exports(folder)
            for side in "AB":
                page = folder/side/"index.html"
                source = page.read_text(encoding="utf8")
                page.write_text(source.replace("encode(raw).length<=32000000",
                                               "encode(raw).length<=0"), encoding="utf8")
            small = exports(folder)
            for s in "AB":
                small[s] = dict(pair[s], changes=small[s]["changes"])
            run_pair(pair, "const small="+json.dumps(small)+";"+r"""
const orig=json(first), raw=json(small);
const next=advance(small,first);
for(const s of "AB")assert.deepEqual(next.pair[s].changes.suspects,pair[s].changes.suspects);
assert.equal(json(first),orig);assert.equal(json(small),raw);
display(next);assert.match(field("riskInfo").textContent,/прежней/);
assert.deepEqual(advance(small,JSON.parse(json(next))),next);
assert.deepEqual(advance(pair,next),first);
assert.throws(()=>advance(next.pair));
for(const mutate of [c=>delete c.pauseSource,c=>c.pauseSource="prior",
 c=>c.pauseSource="?",c=>c.suspects=pair.A.changes.suspects]){
 const p=structuredClone(small);mutate(p.A.changes);assert.throws(()=>advance(p,first));
}
const added=structuredClone(small);
added.B.notes.push({...added.B.notes[0],from:.5,to:.5,id:"x".repeat(36)});
const resumed=advance(added,first);
assert.equal(resumed.pair.B.notes.length,2);
assert.deepEqual(resumed.first,first.first);
const both=structuredClone(small);
for(const x of Object.values(both)){delete x.changes.cellPeaks;x.changes.peaksSource="size"}
const twice=advance(both,first);
assert.deepEqual(twice.pair.A.changes.cellPeaks,pair.A.changes.cellPeaks);
assert.deepEqual(twice.pair.B.changes.suspects,pair.B.changes.suspects);
const clash=structuredClone(pair);clash.A=small.A;clash.B.changes.suspects[0][1]-=.2;
assert.throws(()=>advance(clash,first));
display(advance(small));assert.match(field("riskInfo").textContent,/неизвестно/);
const partial=structuredClone(pair);
for(const x of Object.values(partial)){x.changes.suspects.pop();x.changes.outside=1}
display(advance(partial));assert.match(field("riskInfo").textContent,/за шкалой.*1/);
partial.A.changes.outside=2;assert.throws(()=>advance(partial));
""")
            js(folder/"A"/"index.html", """
const invalid=[.2,0,"first",[],null,endPTS+3];
held.add(invalid);
const out=screenChanges([invalid,...f],8);
assert.equal(out.outside,1);assert.equal(out.suspects.length,3);
""")
