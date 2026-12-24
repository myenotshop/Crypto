'use strict';
// Stress only. No second dispatch. Does a terminal cancellation leave a real
// residual? The venue here is a test oracle, never a real account.
const {sample,settlement}=require('./auto-case'),{open}=require('./auto-a'),L=require('./ledger');
const assert=require('node:assert/strict');
const rows=[];
for(const side of [1,-1])for(const late of [0,10])for(const repair of ['canceled','rejected']){
  for(const fault of ['full','silence','reject','partialOpen','partialFinal','partialNoTotal',
    'lateFill','externalClose','externalReduction','staleCut','acceptedLate','inFlight','wrongAccount']){
    const x=sample({side,late,repair}),db=open(':memory:');
    db.enroll(x.binding,x.plan);db.observe(x.plan.permit,0,x.log,x.scope,x.packets);
    const intent=db.claim(x.request),qty=intent.qty;
    let s=x.state;
    const add=(type,t,data)=>{s=L.step(s,{type,t,id:'k'+t,...data}).state;};
    add('sent',intent.at,{command:intent.id});
    const fill=(t,tradeId,q)=>add('fill',t,{tradeId,order:intent.id,price:999000,qty:q});
    const ack=(t,status,filled)=>add('order',t,{status,order:intent.id,filled});
    const remote=settlement(x,intent,999000,60500);
    const o=remote.finalOrder;
    const partial=['partialOpen','partialFinal','partialNoTotal','lateFill','externalClose','externalReduction'].includes(fault);
    if(partial){
      fill(60200,'end',qty/2);remote.fills.at(-1).qty=qty/2;
      remote.position=side*qty/2;o.filled=qty/2;
      if(fault==='partialOpen'){o.status='accepted';remote.live=[intent.id];}
      else if(fault==='lateFill'){
        ack(60300,'canceled',qty);
        remote.fills.push({...x.binding,order:intent.id,tradeId:'lateEnd',price:999000,qty:qty/2});
        o.filled=qty;remote.position=0;
      }else{
        o.status='canceled';
        ack(60300,'canceled',fault==='partialNoTotal'?undefined:qty/2);
        if(fault==='externalClose')remote.position=0;
        if(fault==='externalReduction')remote.position=side*5;
      }
    }else if(fault==='reject'||fault==='silence'){
      if(fault==='reject')ack(60200,'rejected');
      o.status=fault==='reject'?'rejected':'unknown';o.filled=0;
      remote.fills.pop();remote.position=side*qty;
      if(fault==='silence')remote.complete=false;
    }else{
      fill(60200,'end',qty);
      if(fault==='staleCut')remote.asOf=60100;
      if(fault==='acceptedLate')remote.live=[intent.id];
      if(fault==='inFlight')remote.outboundPending=1;
      if(fault==='wrongAccount')remote.account='other';
    }
    const log=L.dump(s);
    const result=db.reconcile(x.plan.permit,log,remote,60550);
    const retry=db.claim({...x.request,now:60550});
    assert.equal(result.status,fault==='full'?'flat':'review');
    assert.equal(retry.reason,'already_reserved');
    assert.ok(result.blockNew&&retry.blockNew);
    rows.push({side,late,repair,fault,initial:qty,modelPosition:L.report(s).position,
      remotePosition:remote.complete?remote.position:null,orderStatus:o.status,
      verified:result.status,reason:result.reason??null,repeat:retry.decision});
    db.close();
  }
}
console.log(JSON.stringify({synthetic:true,rows:rows.length,flat:rows.filter(r=>r.verified==='flat').length,
  review:rows.filter(r=>r.verified==='review').length,repeats:rows.filter(r=>r.repeat!=='hold').length,cases:rows},null,1));
