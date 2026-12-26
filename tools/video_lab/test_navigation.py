"""Test the fixed UI script under Node with a small in-memory DOM, no codecs."""
from pathlib import Path
import shutil
import subprocess
import unittest


DOM = """
const assert=require("node:assert/strict");
function element(){
 return {requestVideoFrameCallback(cb){this.frame=cb},children:[],dataset:{},append(b){this.children.push(b)},querySelector(){return null},
 classList:{toggle(k,t){this.active=t}},pause(){this.paused=true},play(){this.paused=false},
 removeAttribute(k){delete this[k]},videoWidth:64,readyState:1,duration:12,reportValidity(){return true},
 get valueAsNumber(){return Number(this.value)}};
}
const elements={},document={getElementById(id){return elements[id]??=element()},createElement:element};
"""

@unittest.skipUnless(shutil.which("node"), "Optional Node test runtime")
class Navigation(unittest.TestCase):
    def test_controls(self):
        js = Path(__file__).with_name("review.html").read_text(encoding="utf8")
        script = js.split("<script>")[1].split("</script>")[0]
        fixture = DOM + """
const cue={start_pts_s:5.25,end_pts_s:6,text:"</script> проверка",flags:[],number:1};
document.getElementById("data").textContent=JSON.stringify({
 frames:[[5,5000,"first",[],null,5.25],[5.25,5250,"candidate",[2],"continuous",5.5],
 [5.5,5500,"incomplete_pair",[2],"continuous",5.75],[7,7000,"identical",[],"gap",null]],
 speech:{media:{start_s:1,streams:[{kind:"video",first_pts_s:5,last_end_s:13}],container_family:"webm"},sound:{origin_pts_s:1.5},
 captions:{rows:[cue,{...cue,number:2,end_pts_s:null,text:"дубль"}]}},base:"1/1000"});
"""
        checks = """
assert.equal(playerOrigin(),null);
v.frame(0,{presentedFrames:1,mediaTime:4});
el("cues").children[0].onclick();
assert.equal(v.currentTime,4.375);assert.equal(a.currentTime,3.75);
assert.ok(el("selected").textContent.includes("№2"));
assert.ok(el("cues").children[0].textContent.includes(cue.text));
assert.equal(el("before").src,"screen/frame-000000000.png");
assert.equal(el("after").src,"screen/frame-000000001.png");
el("clip").onclick();assert.equal(v.currentTime,2.25);assert.equal(v.paused,false);
v.currentTime=6.26;v.ontimeupdate();assert.equal(v.paused,false);v.currentTime=7.01;v.ontimeupdate();assert.equal(v.paused,true);
el("change").onclick();assert.equal(el("before").hidden,true);
assert.equal(el("after").src,undefined);assert.match(el("note").textContent,/не сохранена/);
el("time").value=6;el("jump").onclick();assert.match(el("note").textContent,/не подтверждено/);
el("next").onclick();assert.equal(current,3);
el("filter").oninput({target:{value:"дубль"}});
assert.equal(el("cues").children[0].hidden,true);
assert.equal(el("cues").children[1].hidden,false);
el("cues").children[1].onclick();assert.match(el("range").textContent,/неизвестен/);
v.duration=3;v.onloadedmetadata();assert.match(el("problem").textContent,/сопоставить/);
v.currentTime=9;v.ontimeupdate();assert.match(el("live").textContent,/9.000/);
assert.equal(target,5.25);
"""
        subprocess.run(["node", "-"], input=(fixture+script+checks).encode(), check=True, timeout=10)

    def test_partial_page(self):
        page = Path(__file__).with_name("review.html").read_text(encoding="utf8")
        script = page.split("<script>")[1].split("</script>")[0]
        setup = """
const location={pathname:"/C:/work/review-123/pending/A/index.html"};
const main={hidden:false};
document.querySelector=()=>main;
assert.throws(()=>{
"""
        checks = """
},/not_ready/);
assert.equal(main.hidden,true);
assert.equal(document.getElementById("movie").src,undefined);
"""
        subprocess.run(["node", "-"], input=(DOM+setup+script+checks).encode(), check=True, timeout=10)
