"""Two simultaneous edits, a faint transition and a delayed annotation."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from review import build
from test_journal import js
from test_navigation import DOM


def sample(root, noisy=False):
    pixels = bytearray()
    for i in range(32):
        for y in range(48):
            for x in range(64):
                value = 50
                if i >= 4 and y == 2 and x < 8:
                    value = 60
                if i >= 8 and ((x == 1 and y == 1) or (x >= 50 and y == 47)):
                    value = 210
                if noisy:
                    value += ((x*79 + y*37 + i*13) % 9) - 4
                pixels.append(value)
    target = root / ("noise.mp4" if noisy else "two.webm")
    opts = ["-c:v", "libx264", "-crf", "23"] if noisy else ["-c:v", "libvpx-vp9", "-lossless", "1"]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo",
                    "-pix_fmt", "gray", "-s", "64x48", "-r", "8", "-i", "-", *opts,
                    str(target)], input=pixels, check=True, timeout=20)
    return target


def exports(folder):
    return {s: json.loads(js(folder/s/"index.html", """
show(side==="A"?1:0);
el("memo").value="Только указатель";el("addPoint").onclick();
let savedBlob;
URL.createObjectURL=b=>{savedBlob=b;return "blob:local"};
global.setTimeout=()=>{};
document.createElement=()=>({click(){}});
(async()=>{
 el("save").onclick();
 await el("checkFile").onchange({target:{files:[savedBlob]}});
 console.log(declaration());
})()
""", side=s)) for s in "AB"}


def run_pair(pair, checks):
    script = Path(__file__).with_name("compare.html").read_text(encoding="utf8").split("<script>")[1].split("</script>")[0]
    setup = DOM + script + "\nconst pair=" + json.dumps(pair) + ";\n" + """
const info=()=>field("changeInfo").textContent, rows=()=>field("changeRows").textContent;
const first=advance(pair);
display(first);
function later(){
 const updated=structuredClone(pair);
 updated.B.notes.push({...updated.B.notes[0],from:.5,to:.5,id:"x".repeat(36)});
 const saved=JSON.parse(json(advance(updated,first)));
 inspectPair(saved.pair);
 accept(saved,false);
 return saved;
}
"""
    subprocess.run(["node", "-"], input=(setup+checks).encode(), check=True, timeout=20)


@unittest.skipUnless(shutil.which("node"), "Node required")
class ChangeHistory(unittest.TestCase):
    def test_first_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            movie = sample(root)
            pair = exports(build(movie, root, budget=0))
            self.assertEqual(pair["A"]["changes"]["entries"], [[4, .5, 0], [8, 1, 0]])
            run_pair(pair, """
assert.match(rows(),/№8 .*точки A до обмена .*ячеек 2 \\(0, 15\\)/);
const state=later();
assert.match(info(),/без точки у обеих 1/);
assert.match(rows(),/№4 .*после обмена B/);
field("allChanges").checked=true;field("allChanges").onchange();
assert.match(rows(),/№4 /);
assert.doesNotMatch(rows(),/№8 /);
assert.deepEqual(state.first,[1,1]);assert.deepEqual(state.links,[]);
for(const mutate of [c=>c.details[0][0]=65536,c=>c.details[0][1]=-1,
 c=>c.details.pop(),c=>c.threshold=256,c=>c.threshold=2,c=>c.details[0][0]=3]){
 const p=structuredClone(pair);mutate(p.B.changes);assert.throws(()=>advance(p));
}
const old=structuredClone(pair);
old.B.changes=null;
assert.throws(()=>advance(old),/Сверьте/);
for(const s of "AB"){
 const {entries,count}=pair[s].changes;
 old[s].changes={entries,count};
}
assert.throws(()=>advance(old,first));
display(advance(old));
assert.match(info(),/Порог неизвестен/);
assert.match(rows(),/пик неизвестны/);
display(advance(pair,advance(old)));
assert.match(info(),/Порог 1/);
""")
            high = exports(build(movie, root, threshold=40, budget=0))
            self.assertEqual(high["A"]["changes"]["entries"], [[8, 1, 0]])
            run_pair(high, 'assert.match(info(),/Порог 40 .*неполный список/);')
