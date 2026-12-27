"""Synthetic event sequences for the inline review page. No network or lesson."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from test_navigation import DOM


@unittest.skipUnless(shutil.which("node"), "Node required")
class Coverage(unittest.TestCase):
    def run_page(self, checks, *, mode="normal", saved="", side="A", shift=125):
        script = Path(__file__).with_name("review.html").read_text(encoding="utf8").split(
            "<script>")[1].split("</script>")[0]
        frames = [[3+i/4, i, "identical", [], None, 3+(i+1)/4] for i in range(8)]
        video = dict(kind="video", first_pts_s=3, last_pts_s=4.75, last_end_s=5)
        audio = dict(kind="audio", first_pts_s=3.125, last_end_s=4.625)
        if mode == "unknown":
            frames[-1][-1] = video["last_end_s"] = None
        if mode == "empty":
            audio.update(frames=0, last_end_s=3.125)
        if mode == "cut":
            audio.update(intervals=[dict(kind="gap", from_s=3.375, to_s=3.5)])
        streams = [video] if mode == "silent" else [video, audio]
        media = dict(start_s=3, duration_s=2, streams=streams, container_family="mp4", sha256="id")
        rows = [dict(number=i, start_pts_s=3.125, end_pts_s=None, text="x", flags=[]) for i in (1, 2)]
        sound = None if mode == "silent" else dict(origin_pts_s=3.125, duration_s=1.4995 if mode=="tail" else 1.5)
        data = dict(reviewId="test", frames=frames, speech=dict(media=media, sound=sound,
                    captions=dict(offset_ms=shift, rows=rows)))
        setup = DOM + 'const location={pathname:"/ready/'+side+'/index.html"};\n'
        setup += 'document.getElementById("data").textContent='+json.dumps(json.dumps(data))+';\n'
        setup += 'const saved='+json.dumps(saved)+';\n'
        setup += """
for(const e of [document,document.getElementById('movie'),document.getElementById('audio')]){
 e.events={};e.addEventListener=(k,cb)=>(e.events[k]??=[]).push(cb);
 e.emit=k=>(e.events[k]||[]).forEach(cb=>cb());e.paused=true;
 e.readyState=4;e.volume=1;e.playbackRate=1;
}
document.documentElement={clientWidth:800,clientHeight:600};
document.getElementById("movie").getBoundingClientRect=()=>({left:0,top:0,right:800,bottom:600,width:800,height:600});
function click(id){el(id).onclick()}
"""
        return subprocess.check_output(["node", "-"], input=(setup+script+checks).encode(),
                                       timeout=15).decode().strip()

    def test_manual_and_legacy(self):
        raw = self.run_page("""
for(const t of streams){
 el("begin").value=t.first_pts_s;el("finish").value=t.last_end_s;
 click(t.kind==="audio"?"markAudio":"markVideo");
}
assert.equal(marks.length,2);click("confirmSound");click("confirmScreen");
assert.deepEqual(gaps(page()).sound,[[3,5]]);assert.deepEqual(gaps(page()).screen,[[3,5]]);
assert.match(el("coverage").textContent,/3–3.125, 4.625–5/);
const old=JSON.parse(snapshot());delete old.log;delete old.format;delete old.scale;delete old.notes;delete old.crc32;
console.log(JSON.stringify(old));
""")
        self.run_page("""
restore(saved);assert.equal(marks.length,2);assert.deepEqual(page(),blank());
assert.match(el("markStatus").textContent,/Старые/);
""", saved=raw)

    def test_visible_normal_speed_only(self):
        self.run_page("""
const normal=v.getBoundingClientRect;
const showBox=b=>{v.getBoundingClientRect=()=>({...normal(),...b})};
v.frame(0,{mediaTime:0,presentedFrames:1});
v.currentTime=0;showBox({top:-601,bottom:-1});v.play();v.emit("playing");
v.frame(1,{mediaTime:.25});assert.match(el("viewState").textContent,/не учитываются/);
showBox({bottom:601});v.frame(2,{mediaTime:.5});
showBox({width:0});v.frame(3,{mediaTime:.75});
showBox({});v.playbackRate=2;v.frame(4,{mediaTime:1});
v.playbackRate=1;v.frame(5,{mediaTime:1.25});
global.visualViewport={offsetLeft:10,offsetTop:0,width:400,height:300};
v.frame(6,{mediaTime:1.5});v.pause();click("confirmScreen");
assert.deepEqual(page().screen,[[5,6]]);
assert.match(el("exportScope").textContent,/осталось 0…4, 6…7/);
assert.match(el("coverage").textContent,/вне звуковой дорожки · 3–3.125, 4.625–5/);
""")

    def test_round_trip(self):
        raw = self.run_page("""
v.frame(0,{mediaTime:0,presentedFrames:1});assert.deepEqual(book,{});
v.play();v.emit("playing");v.frame(1,{mediaTime:.5});v.frame(2,{mediaTime:.75});
document.hidden=true;v.frame(3,{mediaTime:1});document.hidden=false;
v.pause();v.emit("pause");assert.deepEqual(page().screen,[]);
click("confirmScreen");assert.deepEqual(page().screen,[[0,1],[2,4]]);
a.play();a.currentTime=0;listen(0);a.currentTime=.5;listen(500);
a.muted=true;a.currentTime=.75;listen(750);a.muted=false;
a.currentTime=1;listen(1000);a.emit("seeking");a.currentTime=1.25;listen(1250);
a.pause();a.emit("pause");click("confirmSound");
assert.deepEqual(page().heard,[[3.125,3.625]]);
el("begin").value=3.125;el("finish").value=3.5;click("cross");assert.deepEqual(page().checked,[]);
el("finish").value=3.25;click("cross");assert.deepEqual(page().checked,[[3.125,3.25]]);
el("cues").children[1].onclick();click("readCue");assert.deepEqual(gaps(page()).text,[[0,1]]);
el("round").value=2;click("switchRound");assert.deepEqual(page(),blank());
v.play();v.frame(5,{mediaTime:.25});v.pause();click("confirmScreen");
assert.deepEqual(page().screen,[[1,2]]);assert.match(el("overall").textContent,/0…3/);
show(4.25);console.log(snapshot());
""")
        self.run_page("""
for(const edit of [x=>x.pass=0,x=>x.version=4,x=>x.book[1].screen=[[0,8]],
 x=>x.book[2].heard=[[3,4]],x=>x.book[1].read=[[0,3]],x=>x.book[1].checked=[[3,4]]]){
 const obj=JSON.parse(saved);edit(obj.log);assert.throws(()=>restore(JSON.stringify(obj)));
 assert.deepEqual(book,{});
}
restore(saved);assert.equal(snapshot(),saved);assert.equal(pass,2);assert.equal(target,4.25);
click("toScreen");assert.equal(target,3);el("round").value=1;click("switchRound");
click("toScreen");assert.equal(target,3.25);click("toText");assert.equal(chosenCue.number,1);
click("toSound");assert.equal(target,3.625);assert.throws(()=>restore(saved));
""", saved=raw)
        self.run_page('assert.throws(()=>restore(saved));', saved=raw, side="B")
        self.run_page('assert.throws(()=>restore(saved));', saved=raw, shift=250)
        self.run_page("""
el("who").value="Светочка";el("who").onchange();assert.equal(person,"Людочка");assert.ok(el("who").disabled);
const {crc32,...data}=JSON.parse(saved);data.log.person="Светочка";
assert.throws(()=>restore(seal(data)),/участница/);
""", saved=raw)

    def test_edges(self):
        self.run_page('assert.match(el("coverage").textContent,/нет дорожки/)', mode="silent")
        self.run_page('assert.match(el("coverage").textContent,/пусто/)', mode="empty")
        self.run_page("""
assert.match(el("coverage").textContent,/конец неизвестен/);
record("frames",0,8);click("confirmScreen");assert.deepEqual(gaps(page()).frames,[]);
assert.deepEqual(screenTime(page().screen),[[3,4.75]]);
assert.match(el("coverage").textContent,/только точки PTS 4.75/);
""", mode="unknown")
        self.run_page("""
a.play();a.currentTime=0;listen(0);a.currentTime=1;listen(100);
assert.deepEqual(page().played,[]);a.currentTime=0;listen(200);
a.currentTime=.75;listen(950);a.pause();click("confirmSound");
assert.deepEqual(page().heard,[[3.125,3.375],[3.5,3.875]]);
assert.deepEqual(gaps(page()).sound,[[3,3.125],[3.375,3.5],[3.875,5]]);
""", mode="cut")

    def test_grid(self):
        self.run_page("""
assert.deepEqual(minus([[3,13]],union([[3,9],[8,12],[3,9]])),[[12,13]]);
const intervals=[];
for(let l=0;l<9;l++)for(let r=l+1;r<=9;r++)intervals.push([l,r]);
for(const x of intervals)for(const y of intervals)for(const z of intervals){
 const hits=[x,y,z], open=minus([[0,9]],union(hits));
 for(let n=0;n<9;n++)assert.equal(open.some(([l,r])=>l<=n&&n<r),
  !hits.some(([l,r])=>l<=n&&n<r));
}
""")

    def test_natural_audio_end(self):
        self.run_page("""
for(const mode of ["played","seek","jump","hidden","muted","late","manual","rate","zero","ended_seek"]){
 sample=null;book={};a.seeking=false;a.muted=false;document.hidden=false;a.playbackRate=1;a.volume=1;
 a.paused=false;a.ended=false;a.currentTime=1.25;a.readyState=4;listen(100);
 a.currentTime=1.5;a.paused=true;a.ended=mode!=="manual";
 if(mode==="seek")a.emit("seeking");
 if(mode==="ended_seek")a.seeking=true;
 if(mode==="hidden")document.hidden=true;
 if(mode==="muted")a.muted=true;
 if(mode==="rate")a.playbackRate=2;
 if(mode==="zero")a.volume=0;
 listen(mode==="jump"?110:mode==="late"?1500:350);
 listen(351,true);
 assert.deepEqual(page().played,["played","manual"].includes(mode)?[[4.375,4.625]]:[],mode);
}
""")

    def test_wav_tail_roundtrip(self):
        raw = self.run_page("""
a.play();a.currentTime=0;listen(0);a.currentTime=.75;listen(750);
a.pause();a.currentTime=1.3995;listen(1400);listen(1401,true);
click("confirmSound");click("toSound");assert.equal(target,4.5245);
assert.deepEqual(minus(audioBase,page().heard),[[4.5245,4.6245]]);
a.play();a.currentTime=1.3995;listen(2000);a.currentTime=1.5;a.ended=true;a.pause();
listen(2101);listen(2102,true);click("confirmSound");
assert.deepEqual(page().heard,[[3.125,4.6245]]);
console.log(snapshot());
""", mode="tail")
        self.run_page("""
restore(saved);assert.equal(snapshot(),saved);click("toSound");
assert.match(el("activity").textContent,/Вне WAV/);
assert.match(el("overall").textContent,/0[.]5 мс/);
assert.deepEqual(minus(audioBase,page().heard),[]);
assert.deepEqual(gaps(page()).sound,[[3,3.125],[4.6245,5]]);
const fake=JSON.parse(saved).log;fake.book[1].played[0][1]=4.625;
assert.equal(validBook(fake),false);
""", mode="tail", saved=raw)

    def test_quiet_and_pause_interruptions(self):
        self.run_page("""
for(const evt of ["seeking","seeked","volumechange","ratechange","waiting","stalled","error","emptied"]){
 a.play();a.currentTime=.25;listen(100);a.emit(evt);a.pause();a.currentTime=.375;
 listen(225);listen(226,true);assert.deepEqual(page().played,[],evt);
}
a.play();a.volume=.0001;a.emit("volumechange");assert.match(el("volumeWarning").textContent,/ниже/);
a.currentTime=.5;listen(300);a.currentTime=.625;listen(425);
a.volume=.05;a.emit("volumechange");assert.equal(el("volumeWarning").textContent,"");
a.currentTime=.75;listen(550);a.pause();a.currentTime=.875;listen(675);listen(676,true);
assert.deepEqual(page().played,[[3.875,4]]);
""")
