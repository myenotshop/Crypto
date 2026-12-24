'use strict';
// Deterministic artificial lifecycle. Only prices and candle times in market-a
// come from the archive. Time is ms relative to the start of the exercise.
const L=require('./ledger');
const {current}=require('./auto-a');
function sample({account='sim-1',side=1,symbol='TEST',permit='one',entry=1000000,partial=1000000,
    part=40,late=10,repair='rejected',scale=1000000}={}){
  const plan={permit,side,entry,stop:entry-side*Math.max(1,Math.round(entry/100)),
    qty:100,feePpm:400,priceScale:scale,qtyScale:1,protectMs:250,requireTradeId:true};
  const binding={account,instrument:symbol,incident:permit+'-loss',permit};
  Object.assign(plan,{account:binding.account,instrument:symbol});
  const E=permit+':entry',X=permit+':exit:1',P=permit+':protect:1',Q=permit+':protect:2',R=permit+':protect:3';
  let s=L.create(plan),t=0;
  function add(type,x){s=L.step(s,{id:'m'+(++t),t,type,...x}).state;}
  const send=command=>add('sent',{command});
  const order=(order,status,filled)=>add('order',{order,status,filled});
  const fill=(order,qty,price,tradeId)=>add('fill',{order,qty,price,tradeId});
  add('confirmed');send(E);fill(E,100,entry,'in');send(P);order(P,'accepted');
  t=60000;
  add('early_exit',{qty:100});send(X);order(X,'accepted');fill(X,part,partial,'part');
  send(Q);order(Q,'accepted');order(P,'canceled',0);order(Q,'canceled',0);send(R);
  if(repair==='canceled')order(R,'accepted');
  if(repair!=='silent')order(R,repair,repair==='canceled'?0:undefined);
  if(late)fill(X,late,partial,'late');
  order(X,'canceled',part+late);
  const scope={...binding,cycle:'round-1',start:60050,maxAge:current.maxAge,routeFrozen:true,
    outboundPending:0,reserved:false,modelReduceOnly:true};
  const rec=(id,kind,qty,filled,status)=>({id,kind,qty,filled,status,
    side:id===E?side:-side,reduceOnly:id!==E,price:id===E?entry:id===X?null:plan.stop,
    final:['filled','canceled','rejected'].includes(status)});
  const orders=[rec(E,'entry',100,100,'filled'),rec(P,'protect',100,0,'canceled'),
    rec(X,'exit',100,part+late,part+late===100?'filled':'canceled'),
    rec(Q,'protect',100-part,0,'canceled'),rec(R,'protect',100-part,0,repair)];
  const fills=[{order:E,qty:100,price:entry,tradeId:'in'},{order:X,qty:part,price:partial,tradeId:'part'}];
  if(late)fills.push({order:X,qty:late,price:partial,tradeId:'late'});
  const qty=100-part-late;
  for(const r of [...orders,...fills])Object.assign(r,binding);
  const packets=[orders,fills,side*qty].map((data,i)=>({...binding,instrumentWide:true,exclusive:true,foreignActivity:false,cycle:scope.cycle,
    kind:['orders','fills','position'][i],asOf:60100,received:60120+i*10,complete:true,version:'v1',data}));
  const request={...binding,generation:1,cycle:scope.cycle,version:'v1',now:60150,
    recheck:structuredClone(packets).map(p=>({...p,asOf:60145,received:60149,version:'v2'}))};
  return {binding,plan,scope,packets,request,qty,log:L.dump(s),state:s};
}
function settlement(x,a,price,at,tradeId='end'){
  return {...x.binding,instrumentWide:true,exclusive:true,foreignActivity:false,asOf:at,version:'final',complete:true,outboundPending:0,live:[],position:0,
    finalOrder:{...x.binding,id:a.id,side:-x.plan.side,qty:x.qty,reduceOnly:true,filled:x.qty,status:'filled'},
    fills:[...x.packets[1].data,{...x.binding,order:a.id,qty:x.qty,price,tradeId}]};
}
module.exports={sample,settlement};
