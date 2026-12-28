'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const code=['radar.js','history.js','feed.js','view.js','journal.js'].map(read).join('\n');
const Paper=vm.runInNewContext(read('radar.js')+'\nPaper');
const M=60000,T=1700000040000,key='enot-paper-v1',clock=T+16*M;
function page(raw,now=clock){
 const els={},file=[],urls=new Map(),data=new Map([[key,raw]]);
 const document={hidden:false,addEventListener(){},
   getElementById(id){return els[id]??={value:'',classList:{toggle(){},remove(){},add(){}}}},
   createElement(){return {click(){file.push([this.download,urls.get(this.href)])}}}};
 const localStorage={getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)};
 const ctx=vm.createContext({document,localStorage,Blob,Date:class extends Date{static now(){return now}},
   URL:{createObjectURL(blob){urls.set('local',blob);return 'local'},revokeObjectURL(){}},
   setTimeout(){},setInterval(){},clearTimeout(){},AbortController});
 const ui=vm.runInContext(code+'\npaperUI',ctx);
 return {els,data,file,ui,validate:vm.runInContext('validPaperHistory',ctx)};
}
function snap(n,sign=0,px=100){
 const at=T+n*M,s='ETHUSDT',c=Array.from({length:95},(_,i)=>100+sign*.14*Math.max(0,i-79));
 if(!sign)c[94]=px;
 return {T:at,now:at+2000,res:[[s,{T:at,c,v:Array(95).fill(30000)}]],
         books:new Map([[s,{bidPrice:99.99,askPrice:100.01,time:at+1000}]])};
}
function history(){
 let state=Paper.fresh();
 for(const [t,side,price] of [[0,1],[2,0,100],[5,-1],[7,0,100],[10,0,102],[11,1]]){
   const x=snap(t,side,price);
   if(t===5)x.res[0][1].c=x.res[0][1].c.map((_,i)=>101+.14*Math.min(15,94-i));
   state=Paper.step(state,x);
 }
 return JSON.parse(JSON.stringify(state));
}
function damaged(){
 const mutations={
   changedNet:d=>d.log[0].net=9, gap:d=>d.log[0].status='gap', skip:d=>d.log[0].status='skip',
   empty:d=>d.log=[], exit:d=>d.log[0].exit=105, side:d=>d.log[1].side=1,
   overlap:d=>{const x=d.log[1];for(const k of ['T','now','entryAt','exitAt'])x[k]-=M},
   lost:d=>d.log.pop(),cut:d=>{d.log.length=2;d.last=d.log[1].T},
   future:d=>d.last+=365*1440*M,
   text:d=>d.log[0].net='9', time:d=>d.log[0].exitAt++, unaligned:d=>d.log[0].T++,
   inMiddle:d=>d.log[0].status='entered', incomplete:d=>d.log[3].status='closed',
   unknown:d=>d.log[3].status='other', swap:d=>d.log.reverse(), duplicate:d=>d.log.unshift(d.log[0])
 };
 const set={truncated:'{"v":'};
 for(const [name,mutate] of Object.entries(mutations)){
   const d=history();mutate(d);set[name]=JSON.stringify(d);
 }
 return set;
}

test('a valid v1 journal resumes its outstanding plan with the same results',()=>{
 const raw=JSON.stringify(history()),p=page(raw);
 assert.equal(p.els.paperWarn.textContent,'');
 assert.match(p.els.paperTotals.textContent,/-0,641%/);
 assert.equal(p.els.paperOriginal.hidden,true);
 assert.equal(p.data.get(key),raw);
 p.ui.record(snap(13));
 const resumed=JSON.parse(p.data.get(key));
 assert.equal(resumed.costRule,'paper01-5bp-2bp-v1');
 assert.equal(resumed.log.at(-1).status,'entered');
 assert.equal(page(p.data.get(key)).els.paperTotals.textContent,p.els.paperTotals.textContent);
});
test('19 impossible histories cannot affect totals, be overwritten or disappear from export',async()=>{
 const cases=damaged();assert.equal(Object.keys(cases).length,19);
 for(const [label,raw] of Object.entries(cases)){
   const p=page(raw);
   assert.match(p.els.paperWarn.textContent,/прочесть/,label);
   assert.match(p.els.paperTotals.textContent,/недоступны/,label);
   assert.equal(p.els.paperRows.innerHTML,'');
   assert.equal(p.els.paperFile.disabled,true);
   assert.equal(p.els.paperOriginal.hidden,false);
   p.els.paperOriginal.onclick();
   p.ui.record(snap(13));
   assert.equal(p.data.get(key),raw);
   assert.match(p.els.paperTotals.textContent,/Только новая сессия/);
   assert.equal(p.els.paperFile.disabled,false);
   p.els.paperOriginal.onclick();p.els.paperFile.onclick();
   for(const [name,blob] of p.file.slice(0,2)){
     assert.match(name,/original-.*\.txt$/);assert.equal(await blob.text(),raw);
   }
   assert.match(p.file[2][0],/session-.*\.json$/);
   const session=JSON.parse(await p.file[2][1].text());
   assert.deepEqual(session.log.map(x=>x.T),[T+13*M]);
   assert.match(page(p.data.get(key)).els.paperWarn.textContent,/прочесть/);
 }
});
test('version, timestamps, individual costs, malformed counters and unexpected fields fail closed',()=>{
 for(const edit of [
   d=>d.costRule='unknown', d=>d.last++, d=>d.log[3].now+=M, d=>d.log[0].gross+=.01,
   d=>d.log[1].fees=0,d=>d.log[1].slip=0,d=>d.log[1].score=-1,d=>d.log[2].exit=101,
   d=>d.log[3].seriesConflicts=1,d=>d.log[2].eligible=1,d=>d.log[2].historical=true,
   d=>d.log[3].status='entered',d=>d.log[3].entry=1,d=>d.disputed=true
 ]){
   const d=history();edit(d);assert.match(page(JSON.stringify(d)).els.paperWarn.textContent,/прочесть/);
 }
 const p=page('{"v":1,"log":[],"last":0}');
 assert.equal(p.els.paperWarn.textContent,'');
});
test('deterministic replay accepts genuine prefixes including long pauses, gaps and disputed bars',()=>{
 const {validate}=page(null);
 const statuses=new Set();
 let seed=17;
 function random(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n}
 for(let j=0;j<300;j++){
   let state=Paper.fresh(),t=0;
   for(let i=0;i<18;i++){
     t+=[1,2,3,5,8,94,97,101][random(8)];
     const x=snap(t,random(3)-1);
     const mode=random(13);
     if(mode===0)x.now+=M;
     if(mode===1)x.res=[];
     if(mode===2)x.res.push(snap(t,1).res[0]);
     state=JSON.parse(JSON.stringify(Paper.step(state,x)));
     for(const r of state.log)statuses.add(r.status);
     assert.ok(validate(state,x.now),JSON.stringify(state));
   }
 }
 assert.deepEqual([...statuses].sort(),['closed','entered','gap','planned','skip','stale']);
});
