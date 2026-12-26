"""V12. Synthetic journals, isolated Node contexts and real synthetic packages."""
import json
import shutil
import tempfile
import unittest
import zlib
from pathlib import Path

import test_coverage
from pilot import fixture
from review import build
from test_journal import js
from verify import verify

WRITE = r"""
show(3.125,cues[1]);
el("memo").value="  Не 15\n</script> 🦝  ";click("addPoint");
show(3.125,cues[0]);el("memo").value=notes[0].text;click("addPoint");
el("round").value=2;click("switchRound");
el("begin").value="3";el("finish").value="5";
el("memo").value="Поправка";el("correction").value="1";click("addRange");
assert.equal(notes.length,3);assert.equal(new Set(notes.map(n=>n.id)).size,3);
assert.equal(notes[2].ref,notes[0].id);assert.deepEqual(book,{});
assert.deepEqual(marks,[]);assert.equal(dirty,true);
console.log(snapshot());
"""


@unittest.skipUnless(shutil.which("node"), "Node needed")
class Notes(unittest.TestCase):
    def setUp(self):
        self.page = test_coverage.Coverage().run_page

    def test_return(self):
        saved = self.page(WRITE, mode="cut")
        payload, crc = saved.rsplit(',"crc32":', 1)
        self.assertEqual(json.loads(saved)["crc32"], "%08x" % zlib.crc32((payload+"}").encode()))
        self.page(r"""
restore(saved);assert.equal(snapshot(),saved);
assert.equal(notes[0].text,"  Не 15\n</script> 🦝  ");
assert.deepEqual(notes.map(n=>[n.pass,n.cue]),[[1,2],[1,1],[2,null]]);
const entries=el("entries").children;
assert.equal(entries[1].textContent,notes[0].text);
entries[0].onclick();assert.equal(chosenCue.number,2);
entries[2].onclick();assert.equal(chosenCue.number,1);
entries[4].onclick();assert.equal(target,3);assert.equal(el("finish").value,5);
assert.deepEqual(book,{});assert.equal(pass,2);
el("filter").value="Поправка";filterCues();assert.ok(el("cues").children.every(b=>b.hidden));
assert.throws(()=>restore(saved));
""", saved=saved, mode="cut")
        self.page(r"""
el("memo").value="тишина";click("addPoint");show(4.999);
el("memo").value="хвост";click("addPoint");assert.equal(notes.length,2);
el("begin").value="4";el("finish").value="3";
el("memo").value="черновик";click("addRange");assert.equal(notes.length,2);
assert.equal(draft(),"черновик");click("save");assert.match(el("markStatus").textContent,/черновик/);
""", mode="silent")

    def test_corruption(self):
        saved = self.page(WRITE.replace("console.log(snapshot());", 'click("readCue");console.log(snapshot());'))
        self.page(r"""
for(const edit of [o=>o.notes.pop(),o=>o.notes.reverse(),o=>o.notes[0].text="подмена",
 o=>o.notes[0].from=4,o=>o.log.book[2].read=[[1,2]],o=>o.log.pass=1,
 o=>o.format=3,o=>delete o.notes,o=>o.other=0]){
 const obj=JSON.parse(saved);edit(obj);assert.throws(()=>restore(JSON.stringify(obj)));
}
for(const edit of [o=>o.notes[0].ref=o.notes[1].id,o=>o.notes[2].to=6,
 o=>o.notes[1].id=o.notes[0].id,o=>o.notes[0].cue=3,o=>o.scale[1]=1,
 o=>o.notes[0].pass=0,o=>o.notes[0].text=" ",o=>o.notes[0].unread=true]){
 const {crc32,...obj}=JSON.parse(saved);edit(obj);assert.throws(()=>restore(seal(obj)));
}
assert.throws(()=>restore(saved.slice(0,-1)));assert.equal(notes.length,0);
assert.deepEqual(book,{});assert.equal(loaded,false);
const {notes:rows,crc32,scale:clock,...old}=JSON.parse(saved);old.format=3;
assert.throws(()=>restore(JSON.stringify({...old,notes:rows})));
restore(JSON.stringify(old));assert.match(el("markStatus").textContent,/без проверки/);
""", saved=saved)

    def test_download_and_race(self):
        self.page(r"""
el("memo").value="one";click("addPoint");
let filename;document.createElement=()=>({click(){filename=this.download}});
global.setTimeout=()=>{};click("save");assert.ok(dirty);
assert.match(filename,/^journal-[0-9a-f-]+\.json$/);
const raw=snapshot(),event=s=>({target:{files:[new Blob([s])]}});
(async()=>{
 await el("checkFile").onchange(event(raw+" "));assert.ok(dirty);
 await el("checkFile").onchange(event(raw));assert.equal(dirty,false);
 el("memo").value="two";click("addPoint");assert.ok(dirty);
 await el("checkFile").onchange(event(raw));assert.ok(dirty);
 const pending=el("checkFile").onchange(event(snapshot()));
 show(4);await pending;assert.ok(dirty);
})();
""")
        self.page(r"""
const pending=el("load").onchange({target:{files:[new Blob([saved])]}});
el("memo").value="новая";click("addPoint");
pending.then(()=>{assert.equal(notes.length,1);assert.equal(notes[0].text,"новая");assert.ok(dirty)});
""", saved=self.page(WRITE))

    def test_separate_packages(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = fixture(root, "reference.mp4")
            ready = build(src, root)
            verify(ready, src)
            a, b = (ready / side / "index.html" for side in "AB")
            saved = js(a, """
el("memo").value="ЛИЧНЫЙ_МАРКЕР_478";el("addPoint").onclick();console.log(snapshot());
""")
            js(b, """
assert.throws(()=>restore(saved));assert.equal(person,"Светочка");
assert.equal(notes.length,0);el("mine").value="ЛИЧНЫЙ_МАРКЕР_478";renderNotes();
assert.equal(el("entries").children.length,0);
el("mine").value="";assert.ok(!JSON.stringify(elements).includes("ЛИЧНЫЙ_МАРКЕР_478"));
el("memo").value="своё";el("addPoint").onclick();
assert.equal(notes.length,1);assert.ok(!snapshot().includes("ЛИЧНЫЙ_МАРКЕР_478"));
""", saved, "B")
            for path in ready.rglob("*"):
                if path.is_file():
                    self.assertNotIn("ЛИЧНЫЙ_МАРКЕР_478".encode(), path.read_bytes())
            verify(ready, src)
