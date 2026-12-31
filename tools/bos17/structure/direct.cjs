'use strict';
// Separate from the locked pilot. Only structural protection is replaced.
// Usage: node direct.cjs Binance-directory output-directory path-to-core/structure.js
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {three,validate,protectedTest,signals,order,net,lock,rules}=require('../round2/sim.cjs');
const [source,out,moduleFile]=process.argv.slice(2);
const hash=raw=>crypto.createHash('sha256').update(raw).digest('hex');
const modulePath=path.resolve(moduleFile);
const {scan,context}=require(modulePath);
assert.equal(hash(fs.readFileSync(modulePath)),fs.readFileSync(path.join(__dirname,'structure.sha256'),'utf8').trim());
const manifest=new Map(fs.readFileSync(path.join(__dirname,'../binance/manifest.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(s=>{const r=s.split(',');return [r[0],r[4]]}));
const points=[['asset','tf','period','touch_s','break_direction','past24','pilot','new','pilot_A','pilot_B','prior_confirmed_A','prior_known_s','current_B','current_known_s','comparison']];
const reports=[],coverage=[['variant','asset','tf','period','bars','HH_LL','HL_LH','BOS','localCandidates','pilot','samePierceLevel','firstOrNoTarget','noPierce','noClose','ended','edge','episodes']];
function processSeries(b,asset,tf,period,allowReturn){
 validate(b,tf);
 const variant=allowReturn?'thirdReturn':'held';
 const {o,h,l,c,t}=b,n=t.length,a=t.map((v,i)=>[v*1000,o[i],h[i],l[i],c[i]]);
 const s=scan(a,{allowReturn}),events=[],pilot=protectedTest(b,asset,tf,period).events;
 const old=new Set(pilot.map(e=>[e.p,e.direction,e.ref].join('/')));
 assert.equal(s.ambiguous.length,0,'Resolve simultaneous break before using this series');
 const nr={first:0,noPierce:0,noClose:0,ended:0,edge:0};
 const support=s.events.filter(e=>e.type==='CONF');
 for(let k=0;k<support.length;k++){
  const r=support[k],d=-r.d,ref=r.ref,goal=r.previous;
  // A former guard after BOS is provisional. Do not use it as a payoff target.
  if(!k||support[k-1].at<=r.afterBreak||goal===undefined||d*(goal-ref)<=0){nr.first++;continue}
  const next=support[k+1]?.at??Infinity;
  let p=r.at+1;
  const beyond=i=>d*((d>0?h:l)[i]-ref)>0;
  while(p<n&&p<next&&p<=r.at+48&&!beyond(p))p++;
  if(p>=n){nr.edge++;continue}
  if(p>=next||p>r.at+48){nr.noPierce++;continue}
  // Freeze cancellation at first touch. Do not use a different level from later history.
  const stop=d<0?Math.max(...h.slice(r.extreme,p)):Math.min(...l.slice(r.extreme,p));
  let j=p;
  while(j<n&&j<next&&j<p+6&&d*(c[j]-ref)<=0)j++;
  if(j===p+6||j>=next){nr.noClose++;continue}
  if(j+12>=n){nr.edge++;continue}
  let when=13,terminal='open';
  for(let i=p;i<=j+12;i++){
    const hit=d*((d>0?h:l)[i]-goal)>=0,bad=d*((d>0?l:h)[i]-stop)<=0;
    if(hit||bad){when=i-j;terminal=hit&&bad?'both':hit?'target':'cancel';break}
  }
  if(when<=0){nr.ended++;continue}
  const e={variant,asset,tf,period,j,p,direction:d,ref,goal,stop,when,terminal,at:r.at,hits:{},orders:{}};
  // Keep pilotBody's original origin at the wick, independently of C1.
  let count=0;
  for(let i=p;i<=j+5;i++)if(o[i]!==c[i]&&d*((d>0?Math.max:Math.min)(o[i],c[i])-ref)>0&&++count===3){
   if(i>j)e.hits.body=i-j;break;
  }
  e.s=signals(b,e);
  for(const name of rules)e.orders[name]=order(b,e,e.s[name]);
  assert.ok(e.at<p&&p<=j&&d*(goal-ref)>0&&d*(stop-ref)<0);
  events.push(e);
 }
 if(!allowReturn){
  const step=t[1]-t[0];
  const key=e=>e.p+':'+e.direction;
  const byKey=es=>new Map(es.map(e=>[key(e),e]));
  const left=byKey(pilot),right=byKey(events);
  assert.equal(left.size,pilot.length);assert.equal(right.size,events.length);
  for(const k of new Set([...left.keys(),...right.keys()])){
   const x=left.get(k),y=right.get(k),e=x||y,p=e.p;
   // Replay to BEFORE the first touched bar, including only completed CONF.
   const view=scan(a.slice(0,p)),last=view.events.at(-1);
   const current=last?.type==='CONF'&&last.d===-e.direction?last:null;
   const prev=current?view.events.at(-2):null;
   const prior=prev?.type==='CONF'&&prev.d===current.d?prev:null;
   if(y){assert.equal(current?.ref,y.ref);assert.equal(prior?.ref,y.goal);assert.equal(current.at,y.at)}
   const label=!current?'no_same_guard':!prior?'first_after_start_or_BOS':!x?'new_only':
      x.ref!==current.ref?'other_B':x.goal!==prior.ref?'other_A':'same_AB';
   const trend=require(modulePath).direction(a,p-1);
   points.push([asset,tf,period,t[p],e.direction,p<24?'unknown':trend===1?'up':trend===-1?'down':'unclear',+!!x,+!!y,
    x?.goal,x?.ref,prior?.ref,prior?t[prior.at]+step:'',current?.ref,current?t[current.at]+step:'',label]);
  }
 }
 const same=events.filter(e=>old.has([e.p,e.direction,e.ref].join('/'))).length;
 const local=allowReturn?'':context(a,tf,s).flags.length;
 coverage.push([variant,asset,tf,period,n,s.marks.length-support.length,support.length,s.events.filter(e=>e.type==='BOS').length,local,pilot.length,same,...Object.values(nr),events.length]);
 assert.equal(Object.values(nr).reduce((a,b)=>a+b,0)+events.length,support.length);
 reports.push(...lock(events));
}
for(const period of ['older','recent'])for(const asset of ['BTC','ETH','SOL','XRP','LINK'])for(const tf of ['15m','1h','1m']){
 const name=(period==='older'?'older':'')+asset+tf+'.json',raw=fs.readFileSync(path.join(source,name));
 assert.equal(hash(raw),manifest.get(name),name);
 const b=JSON.parse(raw);
 for(const mode of [false,true]){
   processSeries(b,asset,tf,period,mode);
   if(tf==='1m')processSeries(three(b),asset,'3m',period,mode);
 }
}
fs.mkdirSync(out,{recursive:true});
const write=(name,rows)=>fs.writeFileSync(path.join(out,name+'.csv'),rows.map(r=>r.join(',')).join('\n')+'\n');
write('selection',coverage);
write('prior',points);
const sums=[['variant','tf','period','signal','episodes','signals','filled','net6_bp_per_entry','net6_bp_per_episode']];
for(const variant of ['held','thirdReturn'])for(const tf of ['15m','1h','1m','3m'])for(const period of ['older','recent','both']){
 const es=reports.filter(e=>e.variant===variant&&e.tf===tf&&(period==='both'||period===e.period));
 for(const k of rules){
   const valid=es.filter(e=>e.orders[k].why==='filled');
   const total=valid.reduce((s,e)=>s+net(e.orders[k],6),0);
   sums.push([variant,tf,period,k,es.length,es.filter(e=>e.s[k]!==undefined).length,valid.length,valid.length?(total/valid.length).toFixed(3):'',es.length?(total/es.length).toFixed(3):'']);
 }
}
write('outcomes',sums);
for(const variant of ['held','thirdReturn']){
 const r=coverage.slice(1).filter(e=>e[0]===variant);
 console.log(variant,r.map(row=>row.slice(4)).reduce((x,y)=>x.map((v,k)=>Number(v)+Number(y[k]))));
}
