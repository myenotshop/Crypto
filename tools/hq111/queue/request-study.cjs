'use strict';
// Offline diagnostic ONLY. Not a replacement for acquisition, requests(), or watch().
const a=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const dir=path.resolve(process.argv[2],'tools/hq110/learning');
for(const [file,sum] of Object.entries({
 learner:'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d',
 request:'854ce8c40190285ce6031a986ab1e8558afa6e2d4249b01d9ab82e9570c235e7',
 transfer:'2c750786a04df245f5206d1b3a88f7c9e6993adf380882df0d1a2e4955b85dac',
 sentinel:'0db9923f83b1dfcaa65ed049bbc6edbbe9f70f01043dce1f56c62fe399358097'
}))a.equal(require('node:crypto').createHash('sha256').update(fs.readFileSync(path.join(dir,file+'.cjs'))).digest('hex'),sum);
const {open,restore}=require(path.join(dir,'learner.cjs'));
const {setup}=require(path.join(dir,'transfer.cjs'));
const {requests}=require(path.join(dir,'request.cjs'));
const {watch}=require(path.join(dir,'sentinel.cjs'));
function refuted(rows){
 const sorted=rows.filter(([x])=>x!==null).sort(([x],[y])=>x-y);
 let turns=0;
 for(let j=1;j<sorted.length;j++){
  const [x,y]=sorted[j],[p,q]=sorted[j-1];
  if(y!==q&&(x===p||++turns>=3))return true;
 }
 return false;
}
function study(m){
 const text=m.save(),receipt=m.head(),asked=requests(text,receipt);
 const known=new Map(),scored=[];
 for(const {e} of JSON.parse(text).ledger){
  if(e.kind==='observe'&&e.split==='learn')known.set(e.id,e);
  const row=known.get(e.id);
  if(!row)continue;
  if(e.kind==='measure')row.x[e.field]=e.value;
  if(e.kind==='feedback')scored.push([row,e.y]);
 }
 return asked.map(({id,field})=>{
  const {skill}=known.get(id);
  const past=scored.filter(([r])=>r.skill===skill).map(([r,y])=>[r.x[field],y]);
  return {id,field,refuted:refuted(past)};
 });
}
const fields=['one','two','three'];
function create(names){
 const m=open(names,{features:names,sources:['teacher','sensor']});
 let at=0;
 function show(id,x,split='learn',skill='box'){
  const t=++at,{version,...r}=m.append({kind:'observe',id,family:id,skill,x,split,at:t,available:t}).answer;
  return r;
 }
 function fill(id,field,value){
  const t=++at,{version,...r}=m.append({kind:'measure',id,field,value,source:'sensor',at:t,available:t}).answer;
  return r;
 }
 const label=(id,y,source='teacher')=>m.append({kind:'feedback',id,y,source,at:++at});
 return {m,show,fill,label};
}
function one(data,ys,serial,omit){
 const {m,show,fill,label}=create(fields),initial=[],final=[],probes=[];
 let missing=0,ordered=0;
 const each=(v,i,split='learn')=>{
  const x=Object.fromEntries(fields.map((f,k)=>[f,split==='learn'&&i===4*k+3?null:v[k]]));
  return show('r'+i,x,split);
 };
 function check(){
  for(const {id,field,refuted} of study(m)){
   missing++;
   if(!omit||!refuted){
    const out=fill(id,field,data.train[Number(id.slice(1))][fields.indexOf(field)]);
    final[Number(id.slice(1))]=out;ordered++;
   }
  }
 }
 for(const [i,v] of data.train.entries()){
  initial[i]=final[i]=each(v,i);
  if(serial&&i%4===3)check();
  if(serial)label('r'+i,ys[i]);
 }
 if(!serial){check();ys.forEach((y,i)=>label('r'+i,y))}
 a.equal(missing,3);
 a.deepEqual(study(m),[]);
 a.equal(restore(m.save(),m.head()).head(),m.head());
 data.probe.forEach((v,i)=>probes.push(each(v,i+12,'probe')));
 return {ordered,initial,final,probes};
}
function run(){
 const results=[];
 for(const start of [129,193])for(const serial of [false,true])for(const task of ['threshold','band','inversion']){
  const row={start,serial,task,original:0,reduced:0,removedFollowUps:0,correct:0,wrong:0,abstain:0};
  for(let seed=start;seed<start+64;seed++){
   const data=setup(seed),{axis,threshold,sign}=data;
   const label=v=>task==='band'?Number(Math.abs(v[axis]-threshold)<=10):Number(v[axis]>=threshold)^sign;
   const ys=data.train.map(label);
   const first=one(data,ys,serial,false),second=one(data,ys,serial,true);
   // First strict comparison failed on followUp at 129/true/threshold/129.
   // Preserve and count that difference. Do not synthesize a missing event.
   for(const k of ['initial','probes'])a.deepEqual(first[k],second[k],[start,serial,task,seed,k].join('/'));
   for(const [i,full] of first.final.entries()){
    const {followUp,...before}=full,{followUp:afterFollow,...after}=second.final[i];
    if(followUp!==afterFollow){
     a.equal(followUp,true);a.equal(afterFollow,undefined);row.removedFollowUps++;
    }
    a.deepEqual(before,after,[start,serial,task,seed,'final',i].join('/'));
   }
   row.original+=first.ordered;row.reduced+=second.ordered;
   second.probes.forEach(({value},i)=>{
    const y=label(data.probe[i])^Number(task==='inversion');
    row[value===null?'abstain':value===y?'correct':'wrong']++;
   });
  }
  a.equal(row.removedFollowUps,row.original-row.reduced);a.equal(row.original,192);a.equal(row.correct+row.wrong+row.abstain,2048);
  if(!serial)a.equal(row.reduced,row.original);
  results.push(row);
 }
 return results;
}
// A two-turn coordinate still vetoes a prediction. Never remove it.
function small(){
 const {m,show,label,fill}=create(['v','x']);
 for(const [v,x,y] of [[10,0,0],[30,2,1],[40,4,1],[20,6,0]]){
  show('r'+v,{v,x});label('r'+v,y);
 }
 a.equal(show('q',{v:15,x:null}).reason,'alternative_fit');
 a.deepEqual(study(m),[{id:'q',field:'x',refuted:false}]);
 a.equal(fill('q','x',0).value,0);
 a.equal(refuted([[0,0],[0,1]]),true);
 a.equal(refuted([[0,0],[null,1],[2,1],[4,1],[6,0]]),false);
 for(const skill of ['box','other'])for(const split of ['learn','probe']){
  const {m,show,label}=create(['x']);
  for(const x of [0,1,2,3]){
   show('k'+x,{x},split,skill);label('k'+x,x%2);
   if(x===2){show('a',{x:null});a.equal(study(m)[0].refuted,false)}
  }
  a.equal(study(m)[0].refuted,skill==='box'&&split==='learn');
 }
}
// Same learner output, different refusal at the range gate. The observer
// uses all coordinates, even one that the classifier cannot use.
function monitor(omit,repeat){
 const {m,show,label,fill}=create(['v','x']);
 for(const [v,x,y] of [[10,0,0],[31,1,1],[20,2,0],[42,3,1]]){
  show('r'+v,{v,x});label('r'+v,y);
 }
 show('r15',{v:15,x:null});a.equal(study(m)[0].refuted,true);
 if(!omit)fill('r15','x',9);label('r15',0);
 const g=watch({text:m.save(),receipt:m.head(),judge:'judge',skill:'box',expires:100,backlog:'drain'});
 const ask=(at,v,x)=>g.ask({id:'p'+at,family:'p'+at,skill:'box',kind:'observe',split:'probe',x:{v,x},available:at,at});
 ask(20,11,1);g.verify({kind:'feedback',id:'p20',y:0,source:'judge',at:21});
 ask(22,37,2);g.verify({kind:'feedback',id:'p22',y:1,source:'judge',at:23});
 return ask(24,repeat?15:14,repeat?null:8);
}
small();
a.equal(monitor(false,false).value,0);
a.equal(monitor(true,false).reason,'outside_range');
a.equal(monitor(false,true).value,0);
a.throws(()=>monitor(true,true),/repeated vector/);
console.log(JSON.stringify(run(),null,2));
