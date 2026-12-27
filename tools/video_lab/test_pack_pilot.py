"""One-file pilot through the unpacked runtime. Tk and browser events simulated."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from pack_pilot import FILES, NAME, build_zip
from test_journal import js
from test_navigation import DOM


RUN = """
from pathlib import Path
from unittest.mock import Mock, patch
import own, recover, reopen
from pilot import fixture
from review import manifest
home = Path.cwd().parent
movie = fixture(home, 'reference.mp4').rename(home/'Урок 1.mp4')
ui = Mock()
ui.file.return_value = movie
ui.choice.return_value = 'none'
ui.confirm.return_value = True
launch = Mock()
with patch('review.shutil.copytree', side_effect=OSError('interruption')):
    try:
        own.run(ui, home, launch)
    except OSError:
        pass
    else:
        raise AssertionError('missing interruption')
launch.assert_not_called()
point, = home.glob('EnotVideo/record-*/review-*/recover.json')
pin, = home.glob('EnotVideoPins/*.sha256')
ui.file.side_effect = [point, pin, movie]
ready = recover.dialog(ui)
ui.show_stamp.assert_called_once_with(own.fingerprint(ready/'receipt.json'))
assert manifest(ready/'A') == manifest(ready/'B')
for side in 'AB':
    ui.file.side_effect = [ready/'receipt.json', movie]
    ui.choice.return_value = side
    path = reopen.reopen(ui, launch)
    assert path == ready/side/'index.html'
    launch.assert_called_with(str(path))
"""

DOWNLOAD = """
let resultBlob;
URL.createObjectURL=blob=>{resultBlob=blob;return 'blob:local'};
global.setTimeout=()=>{};
document.createElement=()=>({click(){}});
global.confirm=()=>true;
"""


def compare(script, data, checks):
    code = DOM + script + DOWNLOAD + "\nconst input=" + json.dumps(data) + ";\n"
    return subprocess.check_output(["node", "-"], input=(code+checks).encode(), timeout=15).decode().strip()


@unittest.skipUnless(shutil.which("node"), "Node required for the simulated UI")
class Pack(unittest.TestCase):
    def test_clean_restore_and_compare(self):
        with tempfile.TemporaryDirectory(prefix="Уроки 100% ! ") as tmp:
            root = Path(tmp)
            archive = build_zip(root)
            with self.assertRaises(FileExistsError):
                build_zip(root)
            app = root / NAME
            with ZipFile(archive) as z:
                self.assertEqual(z.namelist(), [NAME+"/"+n for n in FILES+["SHA256SUMS.txt"]])
                z.extractall(root)
            for line in (app/"SHA256SUMS.txt").read_text().splitlines():
                digest, name = line.split("  ")
                self.assertEqual(sha256((app/name).read_bytes()).hexdigest(), digest)
            subprocess.run([sys.executable, "-B", "-E", "-c", RUN], cwd=app, timeout=120, check=True)
            ready, = root.glob("EnotVideo/record-*/review-*/ready")
            pair = {}
            for side in "AB":
                page = ready/side/"index.html"
                saved = js(page, """
show(1.1);
el("memo").value=side==="A"?"Линия":"Метка";
el("addPoint").onclick();
""" + DOWNLOAD + """
el("save").onclick();
resultBlob.text().then(raw=>console.log(raw));
""", side=side)
                raw = js(page, """
restore(saved);
assert.equal(target,1.1);
assert.throws(()=>declaration());
""" + DOWNLOAD + """
(async()=>{
 await el("checkFile").onchange({target:{files:[new Blob([saved])]}});
 await el("finishOwn").onclick();
 console.log(await resultBlob.text());
})()
""", saved=saved, side=side)
                self.assertTrue(json.loads(raw)["gaps"]["screen"])
                pair[side] = [raw, sha256(raw.encode()).hexdigest()]
            script = (app/"compare.html").read_text(encoding="utf8").split("<script>")[1].split("</script>")[0]
            snapshot = compare(script, pair, """
(async()=>{
 for(const k of "AB"){
  field(k).files=[new Blob([input[k][0]])];
  field("pin"+k).value=input[k][1];
 }
 field("pinB").value="0".repeat(64);
 await field("load").onclick();
 assert.equal(current,null);
 field("pinB").value=input.B[1];
 await field("load").onclick();
 assert.ok(current,field("status").textContent);
 for(const [k,v] of Object.entries({left:"A1",right:"B1",by:"Тест",why:"Два описания"}))field(k).value=v;
 await field("add").onclick();
 assert.equal(current.links.length,1);
 await field("save").onclick();
 field("copy").files=[resultBlob];
 await field("checkCopy").onclick();
 assert.equal(unsaved,false);
 console.log(await resultBlob.text());
})()
""")
            compare(script, [snapshot, sha256(snapshot.encode()).hexdigest()], """
(async()=>{
 field("old").files=[new Blob([input[0]])];
 field("oldPin").value=input[1];
 await field("restore").onclick();
 assert.equal(JSON.stringify(current),input[0]);
 assert.match(field("rows").textContent,/Линия/);
 assert.match(field("rows").textContent,/Метка/);
})()
""")
