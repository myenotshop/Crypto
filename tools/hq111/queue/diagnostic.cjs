'use strict';
const a=require('node:assert/strict');
const {obs,fb,setup}=require('./cases.cjs');
const old=require('./base/sentinel.cjs'),mod=require('./candidate/sentinel.cjs');
const c=setup(),{backlog,...v4}=c;
const counts={states:0,prefixChecks:0,delay:0,quarantine:0,notReady:0,ready:0,final:0,badEvents:0,wrong:0,compat:0,immediate:0,reasonChanges:0};
const cases=[[14,14,null],[22,29,1],[null,6,null],[35,35,null],[5,7,0]];
function prefix(warm){
 const x=[[obs(10,4),0],[obs(12,24),1]].slice(0,warm);
 const guards=[old.watch(v4),mod.watch(v4),mod.watch(c)];
 for(const [e,y] of x)for(const g of guards){g.ask(e);g.verify(fb(e.at+1,e.at,y));}
 return guards;
}
function branch([l,k,g]){
 a.equal(l.head(),k.head());a.equal(l.save(),k.save());a.equal(l.state(),k.state());counts.compat++;
 return [old.resume(v4,k.save(),k.head()),mod.resume(v4,l.save(),l.head()),mod.resume(c,g.save(),g.head())];
}
function action(q,op,e){
 const [l,k,g]=q;
 const x=l[op](e),y=k[op](e),z=g[op](e);
 a.deepEqual(y,x);
 if(op==='verify')a.equal(x,z); else {a.equal(x.state,z.state);a.equal(z.execution,false)}
 return z;
}
// Ordered initial questions. Every legal interleaving of delayed verdicts,
// with no class, unresolved interval, extrapolation, low and high labels.
// Feedback for a hidden non-class can be 1 or 0, but never corroborates.
function walk(q,t,seen,pending,checked,stop,instant){
 counts.states++;
 const clone=branch(q),query=obs(t,29,28);
 const state=stop?'quarantine':checked===3?'observing':'uncorroborated';
 const result=action(clone,'ask',query);
 counts.prefixChecks++;
 const free=state==='observing'&&!pending.length;
 a.equal(result.value,free?1:null);a.equal(result.state,state);
 if(stop)counts.quarantine++;else if(state!=='observing')counts.notReady++;
 else if(pending.length){counts.delay++;a.equal(result.reason,'pending_reviews');}
 else counts.ready++;
 if(seen===cases.length&&!pending.length){counts.final++;return;}
 if(pending.length){
  const [k]=pending[0],g=q[2];
  for(const e of [fb(t,k,0,'other'),fb(90,k,0),fb(t-1,k,0),fb(t,k,null)]){
   const before=[g.save(),g.head(),g.state()];
   a.throws(()=>g.verify(e));a.deepEqual([g.save(),g.head(),g.state()],before);
   counts.badEvents++;
  }
 }
 if(seen<cases.length){
  const [v,w,ans]=cases[seen],b=branch(q),event=obs(t,v,w);
  const z=action(b,'ask',event);
  a.equal(z.value,free?ans:null);
  if(instant&&pending.length===0){
    let prev=old.resume(v4,q[0].save(),q[0].head()).ask(event);
    if(z.reason!==prev.reason){
      a.equal(prev.reason,'outside_range');a.equal(z.reason,state);
      a.notEqual(state,'observing');a.equal(z.value,null);
      counts.reasonChanges++;
    }
    a.deepEqual({...z,reason:prev.reason},prev);counts.immediate++;
  }
  walk(b,t+1,seen+1,[...pending,[t,ans]],checked,stop,instant&&!pending.length);
 }
 for(let i=0;i<pending.length;i++){
  const [at,pred]=pending[i];
  for(const y of pred===null?[at%2]:[0,1]){
   const mismatch=pred!==null&&pred!==y;
   if(mismatch)counts.wrong++;
   const other=branch(q);action(other,'verify',fb(t,at,y));
   walk(other,t+1,seen,pending.filter((_,j)=>i!==j),pred===null?checked:checked|(1<<y),stop||mismatch,instant);
  }
 }
}
for(const n of [1,2])walk(prefix(n),14,0,[],n===1?1:3,false,true);
console.log(counts);
