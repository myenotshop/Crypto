"""Search is navigation, independent of the two journals."""
from pathlib import Path
import tempfile
import unittest
import shutil

from review import build
from test_change_history import exports, run_pair, sample
from test_journal import js


@unittest.skipUnless(shutil.which("node"), "Node required")
class Context(unittest.TestCase):
    def test_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ready = build(sample(root), root, budget=0)
            js(ready/"A"/"index.html", """
const idx=screenChanges([[0,0,"first",[],null,.1],[.7,7,"identical",[],"gap",.8]],1);
assert.deepEqual(idx.breaks,[[.1,.7]]);
""", side="A")
            run_pair(exports(ready), """
const time=field("changeTime"),result=()=>field("changeResult").textContent;
function enter(input,value){
 input.value=value;input.onkeydown({key:"Enter",preventDefault(){}});
}
accept(first);
enter(time,"0,501");
assert.match(result(),/точного совпадения нет.*до №4 .*после №8 /);
enter(time,"0.5");assert.match(result(),/точно №4 /);
const filter=field("allChanges");filter.checked=true;filter.onchange();
enter(time,"1");assert.match(result(),/точно №8 .*скрыто фильтром.*скрыто фильтром от запроса.*1/);
filter.checked=false;filter.onchange();
const p=structuredClone(pair);
for(const x of [p.A,p.B]){
 x.scale[2]=100;x.scale[3]=91;
 x.changes={threshold:1,count:90,entries:Array.from({length:90},(_,i)=>[i+1,i+(i>=40?3:0),0]),
  details:Array.from({length:90},()=>[1,3]),breaks:[[39.5,43]]};
}
const state=advance(p);accept(state);
enter(time,"40");assert.match(result(),/разрыв видео 39.5–43/);
field("changeNext").onclick();field("changePrev").onclick();
assert.match(rows(),/→ Кадр №41 /);
const rank=field("byPeak");rank.checked=true;rank.onchange();
enter(field("changePage"),"3");assert.match(rows(),/^Кадр №81 /);
accept(decision(state,"A1","B1","Расхождение","Тест","Проверка",options));
assert.equal(time.value,"40");assert.equal(rank.checked,true);assert.match(rows(),/^Кадр №81 /);
enter(field("changePage"),"4");assert.match(result(),/от 1 до 3/);
p.A.changes.breaks=[[39,42]];assert.throws(()=>advance(p));
delete p.A.changes.breaks;display(advance(p));enter(time,"40");assert.match(result(),/неполны/);
p.A.changes.breaks=[[42,39]];assert.throws(()=>advance(p));
""")
