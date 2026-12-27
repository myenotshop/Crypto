"""Full-recording navigation verified against independent RGB byte differences."""
from pathlib import Path
import json
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from review import build
from test_journal import js


@unittest.skipUnless(all(map(shutil.which, ("ffmpeg","ffprobe","node"))), "Node and codecs")
class RGBWalk(unittest.TestCase):
    def test_walk(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            levels = [0,0,1,2,3,4,5,6,6,6,9,13,14,14,50,50,50,51,52,53]
            raw = bytearray()
            for n in levels:
                image = bytearray([44,60,77])*(96*64)
                for i in range(12,84):
                    image[3*(i+96*26)] += n
                raw.extend(image)
            for name,options in (("exact",["libx264rgb","-qp","0"]),
                                 ("lossy",["libx264","-crf","21","-pix_fmt","yuv420p"]),
                                 ("still",["libx264rgb","-qp","0"])):
                path = root/(name+".mp4")
                data = raw if name!="still" else raw[:96*64*3]*len(levels)
                subprocess.run(["ffmpeg","-v","error","-f","rawvideo","-s","96x64",
                                "-pix_fmt","rgb24","-r","25","-i","-","-c:v",*options,str(path)],
                               input=data,check=True,timeout=20)
                decoded = subprocess.check_output(["ffmpeg","-v","error","-i",str(path),
                                                   "-pix_fmt","rgb24","-f","rawvideo","-"],timeout=20)
                if name!="lossy":
                    self.assertEqual(decoded,data)
                stride = 96*64*3
                self.assertEqual(len(decoded),len(levels)*stride)
                expected = [i for i in range(1,len(levels)) if
                            decoded[(i-1)*stride:i*stride] != decoded[i*stride:(i+1)*stride]]
                if name=="exact":
                    self.assertEqual(expected,[2,3,4,5,6,7,10,11,12,14,17,18,19])
                for threshold in ([1,8] if name=="exact" else [8]):
                    folder = build(path,root,budget=0,threshold=threshold)
                    for side in "AB":
                        page = folder/side/"index.html"
                        log = page.parent/"screen"/"frames.jsonl"
                        original = log.read_bytes()
                        checks = "const expectedRGB="+json.dumps(expected)+";"+WALK
                        js(page,checks+(GUARDS if name=="exact" else ""),side=side)
                        self.assertEqual(original,log.read_bytes())


WALK = r"""
const stateRGB=()=>JSON.stringify([book,notes,marks,f,screenChanges(f,d.threshold)]);
const savedRGB=stateRGB();
assert.deepEqual([...rgbIndex(f).steps],expectedRGB);
assert.equal(el("rgbForward").disabled,!expectedRGB.length);
assert.equal(el("rgbBack").disabled,!expectedRGB.length);
for(const dir of ["Forward","Back"]){
 const clickRGB=()=>el("rgb"+dir).onclick();
 const order=dir==="Forward"?expectedRGB:expectedRGB.slice(0,-1).reverse();
 for(const idx of order){
  clickRGB();
  assert.equal(current,idx);
  assert.equal(target,f[idx][0]);
  assert.ok(el("rgbInfo").textContent.includes("Отличие "+(expectedRGB.indexOf(idx)+1)+" из "+expectedRGB.length+" "));
 }
 const end=current;clickRGB();assert.equal(current,end);
}
for(let pos=0;pos<f.length;pos++){
 for(const sign of [-1,1]){
  show(f[pos][0]+0.001);
  const want=(sign>0?expectedRGB:[...expectedRGB].reverse()).find(i=>(i-pos)*sign>0);
  el(sign>0?"rgbForward":"rgbBack").onclick();
  assert.equal(current,want??pos);
 }
}
assert.equal(stateRGB(),savedRGB);
"""
GUARDS = r"""
show(f[7][0]);
for(const id of ["memo","begin","finish","correction","time"]){
 const old=el(id).value;
 el(id).value="1";el("rgbForward").onclick();
 assert.equal(current,7);assert.equal(el(id).value,"1");el(id).value=old;
}
for(const player of [v,a]){
 player.paused=false;el("rgbForward").onclick();assert.equal(current,7);player.paused=true;
}
const pts10=f[10][0];f[10][0]=f[9][0];
el("rgbForward").onclick();assert.equal(current,7);
assert.match(el("rgbInfo").textContent,/Одинаковое время/);f[10][0]=pts10;
el("rgbForward").onclick();assert.equal(current,10);
assert.equal(f[10][6],3);
show(f[7][0]);assert.equal(el("rgbInfo").textContent,"");
for(const kind of ["gap","overlap","unknown"]){
 const copy=f.map(r=>r.slice());copy[9][4]=kind;
 const {risks,steps}=rgbIndex(copy);
 assert.deepEqual([...steps],expectedRGB);
 for(const [from,to] of [[7,10],[10,7]]){
  const label=kind==="unknown"?"неизвестная граница":words[kind];
  assert.ok(rgbRisk(copy,risks,[],from,to).includes(label+" перед №9"));
  assert.match(rgbRisk(copy,[],[8],from,to),/перерыв у №8/);
 }
 assert.equal(rgbRisk(copy,risks,[8],2,5),"");
}
show(f.at(-1)[0]+1);el("rgbBack").onclick();
assert.match(el("rgbInfo").textContent,/исходной метки кадр не подтверждён/);
assert.equal(rgbIndex(f.map(r=>r.slice(0,6))).missing,f.length-1);
assert.equal(stateRGB(),savedRGB);
"""
