"""Synthetic independent own exports and a separate comparison context."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from review import build
from test_journal import js
from test_navigation import DOM
from test_screen import movie


@unittest.skipUnless(shutil.which("node"), "Node required")
class Changes(unittest.TestCase):
    def test_without_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ready = build(movie(root, "webm"), root, budget=0)
            pair = {}
            for side in "AB":
                raw = js(ready/side/"index.html", """
assert.deepEqual(screenChanges(Array(200001).fill([1,0,"candidate"])),{count:200001,entries:null});
show(.5);
el("memo").value="Общее описание";
el("begin").value="0";el("finish").value="1.9";
addNote(true);assert.equal(notes.length,1,el("memoStatus").textContent);
let file;
URL.createObjectURL=b=>{file=b;return "blob:local"};
global.setTimeout=()=>{};
document.createElement=()=>({click(){}});
(async()=>{
 el("save").onclick();
 await el("checkFile").onchange({target:{files:[file]}});
 console.log(declaration());
})()
""", side=side)
                pair[side] = json.loads(raw)
                self.assertEqual(pair[side]["changes"]["entries"],
                                 [[i,i/8,0] for i in (2,3,4,7,11)])
            script = Path(__file__).with_name("compare.html").read_text(encoding="utf8").split("<script>")[1].split("</script>")[0]
            code = DOM + script + "\nconst pair="+json.dumps(pair)+";\n"+"""
const original=json(pair);
const state=advance(pair);
display(state);
const rows=()=>field("changeRows").textContent,info=()=>field("changeInfo").textContent;
assert.match(info(),/без точки у обеих 5/);
assert.match(rows(),/№3 · 0.375 с · без пары PNG/);
assert.equal(original,json(pair));
assert.equal(state.links.length,0);
const restored=JSON.parse(json(state));
inspectPair(restored.pair);
display(restored);
assert.match(rows(),/№11 /);
for(const mutate of [p=>delete p.B.changes,p=>{delete p.B.changes.cellPeaks;delete p.B.changes.details;p.B.changes.entries=null}]){
 const p=structuredClone(pair);mutate(p);
 display(advance(p));assert.match(info(),/неизвестны/);assert.equal(rows(),"");
 assert.throws(()=>advance(p,state));
}
for(const mutate of [p=>p.B.changes.entries[0][2]=1,p=>p.B.changes.count++,
 p=>p.B.changes.entries.reverse(),p=>p.B.changes.entries[0][1]=null]){
 const p=structuredClone(pair);mutate(p);assert.throws(()=>advance(p));
}
const point=pair.A.notes[0];
point.from=point.to=.37500001;
display(advance(pair));assert.match(info(),/у обеих 5/);
point.from=point.to=.375;
display(advance(pair));assert.match(info(),/у обеих 4/);

assert.match(rows(),/№3 · 0.375 с · без пары PNG · точки A/);
field("allChanges").checked=true;field("allChanges").onchange();
assert.doesNotMatch(rows(),/№3 /);
assert.match(info(),/скрыто фильтром 1/);
field("allChanges").checked=false;field("allChanges").onchange();
for(const x of [pair.A,pair.B]){
 x.scale[1]=-1;x.scale[2]=80;x.scale[3]=82;
 x.changes={count:81,entries:Array.from({length:81},(_,i)=>[i+1,i-1,1])};
}
display(advance(pair));assert.match(rows(),/№1 · -1 с/);
field("changeNext").onclick();assert.match(rows(),/№41 /);
field("changeNext").onclick();assert.match(rows(),/№81 /);
assert.equal(field("changeNext").disabled,true);
field("changePrev").onclick();assert.match(rows(),/№80 /);
"""
            subprocess.run(["node","-"],input=code.encode(),check=True,timeout=15)
