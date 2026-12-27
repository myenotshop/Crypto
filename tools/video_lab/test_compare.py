"""Real local review exports, simulated browser events, no imported user material."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from pilot import fixture
from review import build, manifest
from test_journal import js
from test_navigation import DOM


def export(page, side, edits=False):
    return json.loads(js(page, """
assert.throws(()=>declaration());
show(1,cues[1]);
assert.ok(!el("selected").textContent.includes("повтор"));
function point(t,text,id=""){
 show(t);el("memo").value=text;el("correction").value=id;el("addPoint").onclick();
}
point(.1,"линия");point(1,"линия");point(1.8,"</pre>не линия");
""" + ('point(.1,"вертикаль","1");point(.1,"нет","1");' if edits else '') + """
assert.throws(()=>declaration());
let download;
URL.createObjectURL=b=>{download=b;return "blob:local"};
global.setTimeout=()=>{};
document.createElement=()=>({click(){}});
(async()=>{
 el("save").onclick();
 const journal=download;
 await el("checkFile").onchange({target:{files:[journal]}});
 global.confirm=()=>false;
 await el("finishOwn").onclick();assert.equal(download,journal);
 global.confirm=()=>true;
 await el("finishOwn").onclick();
 assert.ok(el("receipt").textContent.includes("SHA256"),el("receipt").textContent);
 assert.equal(await download.text(),declaration());
 console.log(declaration());
 point(2,"ещё");
 assert.throws(()=>declaration());
})()
""", side=side))


@unittest.skipUnless(shutil.which("node"), "Node required")
class Compare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name)
        sub = root / "two.srt"
        sub.write_text("1\n00:00:00,100 --> 00:00:00,400\nТак\n\n"
                       "2\n00:00:01,000 --> 00:00:01,400\nТак\n", encoding="utf8")
        ready = build(fixture(root, "reference.mp4"), root, captions=sub, clock="video")
        before = manifest(ready)
        for side in "AB":
            for name in ("index.html", "speech/result.json"):
                content = (ready/side/name).read_text(encoding="utf8")
                if "repeated_text" in content or "compare.html" in content:
                    raise AssertionError(name)
        pair = {s: export(ready/s/"index.html", s) for s in "AB"}
        more = export(ready/"A/index.html", "A", True)
        if manifest(ready) != before:
            raise AssertionError("review was modified")
        # Rebase independently generated test IDs onto this pair for the update.
        for n in more["notes"][3:]:
            n["ref"] = pair["A"]["notes"][0]["id"]
        more["notes"][:3] = pair["A"]["notes"]
        script = Path(__file__).with_name("compare.html").read_text(encoding="utf8").split("<script>")[1].split("</script>")[0]
        cls.setup = DOM + script + "\nconst pair=" + json.dumps(pair) + ",more=" + json.dumps(more) + ";\n"

    def check(self, code):
        subprocess.run(["node", "-"], input=(self.setup+code).encode(), check=True, timeout=15)

    def test_guards(self):
        self.check("""
for(const mutate of [p=>p.B.notes=[],p=>p.A.binding[2]="B",p=>p.B.scale[1]++,
 p=>p.B.binding[1]="a".repeat(32),p=>p.A.notes=p.B.notes,p=>p.A.binding[7]++,
 p=>p.B.notes[0].ref=p.B.notes[1].id]){
 const p=structuredClone(pair);mutate(p);assert.throws(()=>advance(p));
}
const s=advance(pair);
const p=structuredClone(pair);p.B.notes[1].text+="?";
assert.throws(()=>advance(p,s));
assert.throws(()=>decision(s,"A1","B1","Повтор","А","тест",options));
assert.throws(()=>decision(s,"A1","A2","Согласие","А","тест",options));
""")

    def test_revision(self):
        self.check("""
let s=advance(pair);
function link(a,b,k){
 s=decision(s,a,b,k,"Л","положение линии",[options[1],options[2],options[1]]);
}
link("A1","B1","Расхождение");link("A1","A2","Повтор");link("A2","B3","Повтор");
link("B2","","Только у одной");
assert.equal(s.links.length,4);
display(s);assert.match(field("rows").textContent,/Открыто · Повтор/);
assert.match(field("summary").textContent,/без интервальных заметок у обеих — \\[\\[0,2.432\\]\\]/i);
s=advance({A:more,B:pair.B},s);
assert.throws(()=>advance(pair,s));
const r=analyse(s);
assert.deepEqual(r.history,["пересмотреть","пересмотреть","проверить цепочку","записано"]);
assert.equal(r.rows.length,8);assert.equal(r.rows.filter(x=>x.after).length,2);
assert.equal(r.flags.has("A3"),false);
link("B1","A1","Расхождение");
assert.deepEqual(analyse(s).history,["архив","пересмотреть","проверить цепочку","записано","записано"]);
display(s);assert.match(field("rows").textContent,/пробелы другой стороны здесь — экран, звук/);
assert.match(field("rows").textContent,/<\\/pre>не линия/);
""")

    def test_agreement(self):
        self.check("""
const p=structuredClone(pair), [u,y,d]=options;
function agree(c){return decision(advance(p),"A1","B2","Согласие","А","проверка",c)}
for(const side of "AB")for(const k of ["screen","sound","cross"])p[side].gaps[k]=[];
for(const c of [[u,u,u],[d,d,d],[y,u,d]])assert.throws(()=>agree(c));
const s=agree([u,y,u]);
assert.deepEqual(analyse(s).history,["записано"]);
for(const side of "AB")for(const k of ["screen","sound","cross"]){
 p[side].gaps[k]=[[.4,1]];
 agree([u,y,u]);
 p[side].gaps[k]=[[1,1.1]];
 assert.throws(()=>agree([y,y,y]));
 assert.deepEqual(analyse(s).history,["пересмотреть"]);
 p[side].gaps[k]=[[1,2],[0,.5]];
 assert.throws(()=>advance(p));
 p[side].gaps[k]=[];
}
p.A.notes[0].to=2;
p.B.gaps.screen=[[.4,.5]];
assert.throws(()=>agree([y,y,y]));
""")

    def test_resume(self):
        self.check("""
(async()=>{
 for(const s of "AB"){
  const blob=new Blob([json(pair[s])]);field(s).files=[blob];
  field("pin"+s).value=await digest(await blob.arrayBuffer());
 }
 const pin=field("pinB").value;field("pinB").value="";
 await field("load").onclick();assert.equal(current,null);
 field("pinB").value=pin;await field("load").onclick();assert.ok(current);
 field("left").value="A1";field("right").value="B2";field("why").value="Разные числа";field("by").value="С";
 await field("add").onclick();assert.equal(current.links.length,1);
 let blob;URL.createObjectURL=b=>{blob=b;return "blob:local"};
 global.setTimeout=()=>{};document.createElement=()=>({click(){}});
 await field("save").onclick();
 assert.ok(unsaved);
 field("copy").files=[new Blob(["{}"])];await field("checkCopy").onclick();assert.ok(unsaved);
 field("copy").files=[blob];await field("checkCopy").onclick();assert.equal(unsaved,false);
 const prior=json(current),pinSaved=field("outHash").textContent.match(/[a-f0-9]{64}/)[0];
 field("left").value="A1";field("right").value="B2";field("why").value="Ещё";field("by").value="С";
 await field("add").onclick();assert.notEqual(json(current),prior);
 field("copy").files=[blob];await field("checkCopy").onclick();assert.ok(unsaved);
 current=null;
 field("old").files=[blob];field("oldPin").value=pinSaved;
 await field("restore").onclick();assert.equal(json(current),prior);
 await assert.rejects(read(new Blob([prior+" "]),field("oldPin").value,80000000));
})()
""")
