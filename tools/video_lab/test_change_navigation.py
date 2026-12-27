"""Dense synthetic index. No player events or real media."""
from pathlib import Path
import shutil
import tempfile
import unittest

from review import build
from test_change_history import exports, run_pair, sample


@unittest.skipUnless(shutil.which("node"), "Node required")
class Dense(unittest.TestCase):
    def test_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pair = exports(build(sample(root, True), root, budget=0))
            run_pair(pair, """
const rank=field("byPeak"),filter=field("allChanges"),jump=field("changeJump");
const find=t=>{field("changeTime").value=t;jump.onclick()};
const result=()=>field("changeResult").textContent;
const ids=()=>[...rows().matchAll(/№(\\d+) /g)].map(m=>Number(m[1]));
const order=()=>{rank.checked=true;rank.onchange()};
const original=json(first);
order();
assert.deepEqual(ids(),pair.A.changes.entries.map((r,i)=>[r[0],pair.A.changes.details[i][1]])
 .sort((a,b)=>b[1]-a[1]).map(r=>r[0]));
assert.equal(json(first),original);
for(const n of [81,200000]){
 const p=structuredClone(pair);
 for(const s of "AB"){
  const x=p[s];
  x.scale[1]=-1;x.scale[2]=n+5;x.scale[3]=n+1;
  x.changes={threshold:1,count:n,entries:Array.from({length:n},(_,j)=>[j+1,j-1+(j>=40?5:0),0]),
   details:Array.from({length:n},(_,j)=>[1,j===n-1?255:j===0?1:3])};
 }
 const started=performance.now();
 const state=advance(p);
 display(state);order();
 assert.deepEqual(ids().slice(0,3),[n,2,3]);
 find("39");assert.match(rows(),/^→ Кадр №41 · 44 с/);assert.equal(rank.checked,false);
 find("38");assert.match(rows(),/→ Кадр №40 /);
 find("-0,5");assert.match(rows(),/→ Кадр №2 /);
 filter.checked=true;filter.onchange();find("0");assert.match(rows(),/→ Кадр №4 /);
 filter.checked=false;filter.onchange();
 find(String(n+3));assert.match(result(),new RegExp("№"+n+" "));
 assert.equal(field("changeNext").disabled,true);
 find(String(n+4));assert.match(result(),/нет переходов/);assert.doesNotMatch(rows(),/→/);
 for(const bad of ["","NaN","3с","0x10","1e999"]){find(bad);assert.match(result(),/числом/)}
 order();
 console.log(n,Math.round(performance.now()-started),"ms",new Blob([json(p.A)]).size,"bytes");
 if(n===81){
  const seen=ids();
  while(!field("changeNext").disabled){field("changeNext").onclick();seen.push(...ids())}
  assert.deepEqual(seen,[81,...Array.from({length:79},(_,i)=>i+2),1]);
  assert.equal(json(p),json(state.pair));
 }
 delete p.B.changes.details;
 display(advance(p));assert.equal(rank.disabled,true);assert.equal(rank.checked,false);
 assert.match(info(),/Нет двух наборов/);
 delete p.A.changes;
 display(advance(p));assert.equal(jump.disabled,true);assert.equal(jump.onclick,null);
 assert.equal(result(),"");assert.equal(rows(),"");
}
""")
