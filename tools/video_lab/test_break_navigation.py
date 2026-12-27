"""Two genuine gaps and a synthetic boundary-only index."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from review import build
from test_change_history import exports, run_pair
from test_pause_context import recording


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and FFmpeg required")
class BreakNavigation(unittest.TestCase):
    def test_tail(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            pair=exports(build(recording(root),root,threshold=8,budget=0))
            run_pair(pair,r"""
const range=()=>field("breakRange").textContent, count=()=>field("breakInfo").textContent;
const context=field("breakContext"),num=field("breakNumber");
const next=field("breakNext"),prev=field("breakPrev"),longest=field("breakLongest");
const before=json(first);
assert.match(range(),/1 из 2 · PTS 6–46 с/);
assert.equal(prev.disabled,true);
const pause=field("byPause"),filter=field("allChanges");
pause.checked=true;pause.onchange();
filter.checked=true;filter.onchange();
context.onclick();assert.equal(pause.checked,false);assert.equal(filter.checked,true);
assert.match(rows(),/→ Кадр №48 /);
next.onclick();assert.match(range(),/2 из 2 · PTS 50.375–53.375 с/);
assert.equal(next.disabled,true);
context.onclick();assert.match(field("changeResult").textContent,/нет переходов/);
assert.doesNotMatch(rows(),/→/);
longest.onclick();assert.equal(num.value,"1");
num.value="2";num.oninput();assert.equal(context.disabled,true);num.onkeydown({key:"Enter",preventDefault(){}});
assert.match(range(),/50.375–53.375/);
for(const bad of ["0","-1","3","1e0","1.0",""]){
 num.value=bad;field("breakGo").onclick();assert.equal(context.disabled,true);
}
prev.onclick();assert.equal(num.value,"1");assert.equal(context.disabled,false);
assert.equal(json(first),before);
later();next.onclick();assert.match(range(),/50.375–53.375/);
const p=structuredClone(pair);
for(const x of Object.values(p)){
 x.changes={entries:[],count:0,breaks:[[-1,0],[0,2],[2,4]],uncertainTiming:true};
 x.scale[1]=-1;
}
display(advance(p));assert.match(count(),/неточными/);
longest.onclick();assert.equal(num.value,"2");
context.onclick();assert.match(field("changeResult").textContent,/нет переходов/);
assert.match(field("changeResult").textContent,/^Разрыв 2 из 3 · PTS 0–2 с/);
assert.equal(rows(),"");
p.B.changes.breaks[2][1]=5;
assert.throws(()=>advance(p));
delete p.B.changes.breaks;
display(advance(p));assert.match(count(),/неизвестно/);
assert.equal(range(),"");assert.equal(context.onclick,null);assert.equal(num.onkeydown,null);
for(const x of Object.values(p))x.changes.breaks=[];
display(advance(p));assert.match(count(),/выгрузкам 0/);assert.equal(next.disabled,true);
const n=200000;
for(const x of Object.values(p)){
 x.scale[2]=3*n;x.scale[3]=n+1;
 x.changes={entries:null,count:n,breaks:Array.from({length:n},(_,i)=>[3*i,3*i+(i===n-1?2:1)])};
}
const started=performance.now();
display(advance(p));longest.onclick();
assert.equal(num.value,"200000");assert.match(range(),/599997–599999/);
assert.equal(context.disabled,true);
console.log(n,Math.round(performance.now()-started),"ms");
delete p.A.changes;display(advance(p));assert.equal(range(),"");
assert.equal(longest.onclick,null);assert.equal(num.value,"");
""")
