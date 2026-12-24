'use strict';
const L=require('./ledger'),{evaluate}=require('./exit-policy');
const assert=require('node:assert/strict');
const E='P:entry',P='P:protect:1',Q='P:protect:2',R='P:protect:3',X='P:exit:1',Y='P:exit:2';
function scenario(side=1,part=40,late=0,repair='rejected'){
  const plan={permit:'P',side,entry:100,stop:100-side*3,qty:100,feePpm:400,
    priceScale:1,qtyScale:1,protectMs:100,requireTradeId:true};
  let s=L.create(plan);
  const add=(type,data={})=>{s=L.step(s,{id:'ev'+s.t,t:s.t+1,type,...data}).state;};
  const sent=command=>add('sent',{command});
  const fill=(order,qty,tradeId)=>add('fill',{order,qty,price:100,tradeId});
  const order=(order,status='accepted',filled)=>add('order',{order,status,filled});
  add('confirmed');sent(E);fill(E,100,'a');sent(P);order(P);
  add('early_exit',{qty:100});sent(X);order(X);fill(X,part,'b');
  sent(Q);order(Q);order(P,'canceled',0);order(Q,'canceled',0);sent(R);
  if(repair==='canceled')order(R);
  if(repair!=='silent')order(R,repair,repair==='canceled'?0:undefined);
  if(late)fill(X,late,'c');
  const beforeCancel=s;
  order(X,'canceled',part+late);
  const state=L.restore(L.dump(s),plan);
  const scope={account:'sim',instrument:'ABC',permit:'P',incident:'loss1',
    cycle:'poll1',start:20,maxAge:250,modelReduceOnly:true,routeFrozen:true,outboundPending:0,
    reserved:false,unusedApproval:'once'};
  const qty=100-part-late;
  const packet=(kind,data,i)=>({...scope,kind,data,asOf:100,received:120+i*10,version:'v1',complete:true});
  // Remote script is deliberately independent of ledger/pending.
  const rec=(id,qty,filled,status)=>({id,qty,filled,status,side:id===E?side:-side,
      reduceOnly:id!==E,final:['filled','rejected','canceled'].includes(status)});
  const trades=[[E,100,'a'],[X,part,'b']]; if(late)trades.push([X,late,'c']);
  const packets=[packet('orders',[rec(E,100,100,'filled'),rec(P,100,0,'canceled'),
    rec(X,100,part+late,qty?'canceled':'filled'),rec(Q,100-part,0,'canceled'),
    rec(R,100-part,0,repair)],0),
    packet('fills',trades.map(([order,qty,tradeId])=>({order,qty,tradeId,price:100})),1),
    packet('position',side*qty,2)];
  const approval={...scope,at:150,until:250,token:'once',confirmed:true,version:'v1',id:Y,qty,side:-side};
  return {scope,state,beforeCancel,packets,approval,qty};
}
function trial(x,mode,delay,outcome){
  const {state,scope,packets,approval,qty}=x;
  const human=mode==='B',wait=human?delay:0;
  const gate=(s,p,t,a)=>evaluate(s,scope,p,t,mode,a);
  const horizon=60000;
  if(human)assert.equal(gate(state,packets,150,null).decision,'hold');
  if(wait===null) return {status:'waiting',exposureMs:horizon,remaining:qty};
  const fresh=packets.map(p=>({...p,asOf:p.asOf+wait,received:p.received+wait,version:'fresh-'+wait}));
  const now=150+wait;
  const answer=gate(state,fresh,now,human?{...approval,at:now,until:now+100,version:'fresh-'+wait}:null);
  assert.equal(answer.decision,'simulate_once');assert.equal(answer.qty,qty);
  let s=L.step(state,{id:'dispatch',type:'sent',command:answer.id,t:now}).state;
  s=L.restore(L.dump(s),s.plan);
  assert.equal(gate(s,fresh,now,approval).decision,'hold');
  const at=now+100;
  if(outcome==='filled'||outcome==='half'){
    s=L.step(s,{type:'fill',order:Y,id:'notice',qty:outcome==='half'?qty/2:qty,
      price:100,tradeId:'d',t:at}).state;
  }else if(outcome==='rejected'){
    s=L.step(s,{type:'order',order:Y,id:'refusal',status:'rejected',t:at}).state;
  }
  const r=L.report(s);
  assert.equal(L.pending(s).send.length,0);
  const remaining=Math.abs(r.position);
  assert.equal(remaining,outcome==='filled'?0:outcome==='half'?qty/2:qty);
  return {status:outcome==='silent'?'unconfirmed':r.status,
    exposureMs:remaining?horizon:at,remaining};
}
function run(){
  const pairs=[];
  for(const side of [1,-1])for(const part of [20,40,70])for(const late of [0,10])
  for(const repair of ['rejected','canceled']){
    const x=scenario(side,part,late,repair);
    for(const delay of [0,1000,10000,null])for(const outcome of ['filled','half','rejected','silent']){
      const a=trial(x,'A',delay,outcome),b=trial(x,'B',delay,outcome);
      if(delay===0)assert.deepEqual(a,b);
      pairs.push({side,part,late,repair,delay,outcome,a,b});
    }
  }
  return pairs;
}
module.exports={scenario,run};
if(require.main===module)console.log(JSON.stringify(run()));
