"""Generated files only. Run the page in fresh Node contexts for export/import."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest.mock import Mock

from own import run
from pilot import fixture
from test_navigation import DOM
from test_integrity import make
from test_screen import movie
from verify import verify


def js(page, checks, saved="", side="A"):
    html = page.read_text(encoding="utf8")
    payload = html.split('type="application/json">')[1].split("</script>")[0]
    script = html.split("<script>")[1].split("</script>")[0]
    setup = (DOM + 'const location={pathname:"/ready/'+side+'/index.html"};\n'
             + 'document.getElementById("data").textContent='+json.dumps(payload)+';\n'
             + 'const saved='+json.dumps(saved)+';\n')
    return subprocess.check_output(["node", "-"], input=(setup+script+checks).encode(),
                                   timeout=15).decode().strip()


@unittest.skipUnless(shutil.which("node"), "Node required for page checks")
class Journal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sub = self.root / "метки.srt"
        self.sub.write_text("1\n00:00:00,100 --> 00:00:00,400\nНе так\n\n"
                            "2\n00:00:00,100 --> 00:00:00,500\nПоправка\n", encoding="utf8")

    def prepare(self, src):
        ui = Mock()
        ui.file.side_effect = [src, self.sub]
        ui.choice.side_effect = ["sub", "video"]
        ui.offset.return_value = 100
        ui.reference.return_value = (None, None)
        start = time.monotonic()
        page = run(ui, self.root, Mock())
        elapsed = time.monotonic()-start
        ready = page.parents[1]
        verify(ready, src)
        receipt = json.loads((ready/"receipt.json").read_bytes())
        print(src.suffix, "seconds", round(elapsed, 3), "bytes A+B", receipt["bytes_both"])
        return page

    def test_resume(self):
        src = fixture(self.root, "reference.mp4")
        page = self.prepare(src)
        saved = js(page, """
v.frame(0,{presentedFrames:1,mediaTime:0});
el("cues").children[1].onclick();
assert.equal(target,.2);
assert.equal(a.currentTime,.2);
assert.equal(el("before").src,"screen/frame-000000001.png");
assert.equal(el("after").src,"screen/frame-000000002.png");
assert.match(el("quote").textContent,/№2 · Поправка/);
assert.match(el("selected").textContent,/одинаковое начало/);
assert.match(el("holes").textContent,/хвост/);
for(const id of ["markVideo","markAudio"]){
 el("begin").value=".1";el("finish").value=".3";el(id).onclick();
}
let blob,clicked=false;
URL.createObjectURL=b=>{blob=b;return "blob:test"};
document.createElement=()=>({click(){clicked=true}});
global.setTimeout=()=>{};
el("save").onclick();
assert.ok(clicked);
blob.text().then(raw=>{assert.equal(raw,snapshot());console.log(raw)});
""")
        self.assertEqual(len(json.loads(saved)["marks"]), 2)
        js(page, """
for(const bad of ["{","null",saved.replace('"Экран"','"Чужое"')]){
 assert.throws(()=>restore(bad));assert.equal(marks.length,0);
}
for(const key of [1,2,3,4,5,6,7]){
 const obj=JSON.parse(saved);obj.binding[key]="changed";assert.throws(()=>restore(JSON.stringify(obj)));
}
for(const change of [{pts:9},{cue:3},{marks:[["Звук",0,8]]},{marks:[["Экран",0,0]]}]){
 const obj=Object.assign(JSON.parse(saved),change);
 assert.throws(()=>restore(JSON.stringify(obj)));assert.equal(marks.length,0);
}
const input={files:[{size:saved.length,text:async()=>saved}]};
el("load").onchange({target:input}).then(()=>{
 assert.equal(snapshot(),saved);assert.equal(target,.2);assert.equal(clipEnd,.6);
 assert.match(el("quote").textContent,/№2 · Поправка/);
 assert.throws(()=>restore(saved),/отметки/);
 show(1.1);assert.equal(el("after").src,"screen/frame-000000011.png");
 assert.match(el("selected").textContent,/нет метки/);
 show(2.39);assert.equal(current,23);
});
""", saved)
        reject = 'assert.throws(()=>restore(saved),/Другая/);assert.equal(marks.length,0);'
        js(page.parents[1]/"B/index.html", reject, saved, "B")
        js(self.prepare(src), reject, saved)
        js(self.prepare(fixture(self.root, "edge.webm")), reject, saved)

    def test_sound_gap(self):
        src = make(self.root, "hole.mp4", "-f", "lavfi", "-i", "sine=d=4:r=48000",
                   "-af", "aselect='lt(t,1)+gte(t,2)'", "-c:a", "aac")
        js(self.prepare(src), """
assert.match(el("holes").textContent,/Звук · разрыв/);
assert.match(el("sound").textContent,/Тишина/);
el("begin").value=".5";el("finish").value="2.5";
el("markAudio").onclick();assert.equal(marks.length,0);
el("markVideo").onclick();assert.equal(marks.length,1);
""")

    def test_gap(self):
        page = self.prepare(movie(self.root, "webm", True))
        js(page, """
el("cues").children[1].onclick();assert.equal(target,1.2);
assert.match(el("holes").textContent,f[7][5]===null?/без длительности/:/Экран · разрыв/);
show(2.25);assert.match(el("note").textContent,/не подтверждено/);
assert.equal(el("after").src,undefined);
el("begin").value="1.9";el("finish").value="2.7";
el("markVideo").onclick();assert.equal(marks.length,0);
show(2.5);assert.match(el("note").textContent,/Соседство/);
if(f[7][5]===null){
 el("begin").value="1.875";el("finish").value="2.5";
 el("markVideo").onclick();
 assert.deepEqual(marks,[[uncertain,1.875,null]]);
 assert.match(el("markStatus").textContent,/Интервал не засчитан/);
 assert.ok(!validMark([uncertain,1.875,2.5]));
}
""")
