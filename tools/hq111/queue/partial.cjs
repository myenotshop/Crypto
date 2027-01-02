'use strict';
// Synthetic external clock, paired on question ID. Nothing calls a live service.
const a=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const hash=data=>require('node:crypto').createHash('sha256').update(data).digest('hex');
if(!process.argv[2]) throw Error('node partial.cjs ENGINEERING_ROOT [--rows]');
const root=path.resolve(process.argv[2]), hq=path.join(root,'tools/hq110');
const passport=JSON.parse(fs.readFileSync(path.join(hq,'integration/files.json'),'utf8'));
for(const [name,digest] of Object.entries({
  learner:'1db80248a14c673988665349ee9f02c44f3a77b0301bb8b0c5f506ed0e226f3d',
  sentinel:'0db9923f83b1dfcaa65ed049bbc6edbbe9f70f01043dce1f56c62fe399358097'
})) {
  const rel='tools/hq110/learning/'+name+'.cjs';
  a.equal(passport.sha256[rel],digest);
  a.equal(hash(fs.readFileSync(path.join(root,rel))),digest);
}
const {open}=require(path.join(hq,'learning/learner.cjs'));
const {watch}=require(path.join(hq,'learning/sentinel.cjs'));
const delays=[[3,10],[3,17],[3,30],[10,53]];
const clocks=[[3,3],...delays,...delays.map(([x,y])=>[y,x])];
const worlds=['stable','partial','shared'], modes=['watch4','ready','drain','drainReady'];
const start=100, step=10, n=48, change=16;
const obs=(id,at,available,size,split='probe') =>
  ({kind:'observe',id,family:'family_'+id,at,available,skill:'shapes',split,x:{size}});
const fb=(id,at,y,source='judge')=>({kind:'feedback',id,at,y,source});
function train() {
  const m=open(['size'],{features:['size'],sources:['teacher']});
  [0,300,600,900].forEach((x,i)=>{
    const id='learn'+i,t=2*i+1;
    m.append(obs(id,t,t,x,'learn'));m.append(fb(id,t+1,Number(x>450),'teacher'));
  });
  return {text:m.save(),receipt:m.head(),judge:'judge',skill:'shapes',expires:100000};
}
const config=train();
// Create all question and feedback times before running any of the policies.
function script([A,B],rotation,world) {
  const items=[],events=[];
  for(let i=0;i<n;i++) {
    const [type,y]=[['A',0],['B',1],['A',1],['B',0]][(i+rotation)%4];
    const size=(y?700:100)+i;
    const truth=world!=='stable' && type==='A' && i>=change ? 1-y : y;
    const asked=start+i*step, due=asked+(type==='A'?A:B);
    const q=Object.freeze({i,id:'q'+i,type,size,truth,asked,created:due-1,due,verdict:world==='shared'?y:truth});
    items.push(q);
    events.push({time:asked,op:'ask',q},{time:due,op:'verify',q});
  }
  return {A,B,rotation,world,items,events};
}
function play(s,mode) {
  const drain=mode==='drain'||mode==='drainReady', ready=mode==='ready'||mode==='drainReady';
  const g=watch(drain?{...config,backlog:'drain'}:config);
  for (const [id,t,x,y] of [['left',11,5,0],['right',13,890,1]]) {
    a.equal(g.ask(obs(id,t,t,x)).value,null);
    g.verify(fb(id,t+1,y));
  }
  a.equal(g.state(),'observing');
  const priority=op=>Number(ready ? op==='ask' : op==='verify');
  const events=s.events.slice().sort((l,r)=>l.time-r.time||priority(l.op)-priority(r.op)||l.q.i-r.q.i);
  const pending=new Set(), rows=[];
  let last=-1,rank=0,stopped=null,shown=null;
  for(const {time,op,q} of events) {
    rank=time===last ? rank+1 : 0;
    a.ok(rank<100); last=time;
    const stamp=time*100+rank; // ordinal breaks ties, never advances the external clock
    if(op==='verify') {
      a.ok(time===q.due && time>q.created && pending.delete(q.id));
      const state=g.verify(fb(q.id,stamp,q.verdict));
      if(shown===q.id)shown=null;
      if(state==='quarantine' && stopped===null)stopped=time;
      if(stopped!==null)a.equal(state,'quarantine');
      continue;
    }
    a.equal(rows.length,q.i);a.equal(time,q.asked);
    const out=g.ask(obs(q.id,stamp,time*100,q.size));
    const blocked=drain?pending.size>0:shown!==null;
    const kind=out.value!==null?(out.value===q.truth?'correct':'wrong'):
      out.state==='quarantine'?'quarantine':'wait';
    a.equal(out.execution,false);
    if(stopped!==null)a.equal(kind,'quarantine');
    else if(blocked) {
      a.equal(kind,'wait');
      a.equal(out.reason,drain?'pending_reviews':'awaiting_verdict');
    } else {
      a.equal(out.value,Number(q.size>450)); shown=q.id;
    }
    rows.push({...q,at:stamp,value:out.value,reason:out.reason,kind});
    pending.add(q.id);
  }
  a.equal(rows.length,n);a.equal(pending.size,0);
  const first=s.items.find(q=>q.i>=change&&q.type==='A');
  if(s.world==='partial')a.equal(stopped,first.due);
  else a.equal(stopped,null);
  return {mode,rows,stopDelay:stopped===null?null:stopped-first.asked,receipt:g.head()};
}
const runs=[];
for(const pair of clocks)for(let rotation=0;rotation<4;rotation++) {
  const traces={};
  for(const world of worlds) {
    const s=script(pair,rotation,world);
    const m=Object.fromEntries(modes.map(mode=>[mode,play(s,mode)]));
    traces[world]=m;
    const values=t=>t.rows.map(q=>q.value);
    if(pair.every(x=>x<step))for(const mode of modes)a.deepEqual(values(m[mode]),values(m.watch4));
    if(pair.every(x=>x%step!==0)) {
      a.deepEqual(m.watch4.rows,m.ready.rows);
      a.deepEqual(m.drain.rows,m.drainReady.rows);
    }
    runs.push({A:pair[0],B:pair[1],rotation,world,m});
  }
  for(const mode of modes) {
    const x=traces.stable[mode],y=traces.shared[mode];
    a.equal(x.receipt,y.receipt);
    a.deepEqual(x.rows.map(r=>r.value),y.rows.map(r=>r.value));
  }
}
function tally(group,mode,phase='after',type='both') {
  const out={correct:0,wrong:0,wait:0,quarantine:0,refused:0,waitTicks:0,
    maxWaitTicks:0,fullWait:0,lostCorrect:0,gainedCorrect:0,lostWrong:0,gainedWrong:0};
  const delays=[];
  for(const {m} of group) {
    let seq=0,waiting=0;
    if(m[mode].stopDelay!==null)delays.push(m[mode].stopDelay);
    for(const r of m[mode].rows) {
      if((r.i<change)!==(phase==='before'))continue;
      seq=r.kind==='wait' ? seq+step : 0;
      if(type!=='both'&&type!==r.type)continue;
      const b=m.watch4.rows[r.i];
      a.equal(b.id,r.id);a.equal(b.asked,r.asked);
      out[r.kind]++;
      if(type==='both')out.maxWaitTicks=Math.max(seq,out.maxWaitTicks);
      if(r.kind==='wait'){waiting++;out.waitTicks+=step}
      if(r.kind!==b.kind) {
        if(b.kind==='correct')out.lostCorrect++;
        if(b.kind==='wrong')out.lostWrong++;
        if(r.kind==='correct')out.gainedCorrect++;
        if(r.kind==='wrong')out.gainedWrong++;
      }
    }
    if(type==='both'&&waiting===(phase==='before'?change:n-change))out.fullWait++;
  }
  out.refused=out.wait+out.quarantine;
  a.equal(out.correct+out.wrong+out.refused,group.length*(phase==='before'?change:n-change)/(type==='both'?1:2));
  if(type!=='both'){delete out.maxWaitTicks;delete out.fullWait}
  if(phase!=='before'&&delays.length)out.stopDelayTicks={min:Math.min(...delays),max:Math.max(...delays),sum:delays.reduce((a,b)=>a+b,0),n:delays.length};
  return out;
}
const byMode=(group,phase,type)=>Object.fromEntries(modes.map(key=>[key,tally(group,key,phase,type)]));
const report={n:runs.length,perFlow:n,change,step,pairedHash:hash(JSON.stringify(runs)),
  before:byMode(runs.filter(r=>r.world==='stable'),'before'),after:{},byDelay:{}};
for(const world of worlds) {
  const group=runs.filter(r=>r.world===world);
  report.after[world]=Object.fromEntries(['both','A','B'].map(t=>[t,byMode(group,'after',t)]));
  report.byDelay[world]=Object.fromEntries(clocks.map(([A,B])=>
    [A+'/'+B,byMode(group.filter(r=>r.A===A&&r.B===B),'after')]));
}
console.log(JSON.stringify(process.argv.includes('--rows')?runs:report,null,2));
