'use strict';
const L=require('./ledger'),{sample}=require('./auto-case');
function setup(db,options={}){
  const x=sample(options);
  db.enroll(x.binding,x.plan);db.observe(x.plan.permit,0,x.log,x.scope,x.packets);
  const a=db.claim(x.request);
  if(a.decision!=='simulate_once')throw Error('initial reservation failed');
  return {x,a};
}
function record(x,a,status,filled){
  return {...x.binding,id:a.id,side:a.side,qty:a.qty,kind:'exit',price:null,reduceOnly:true,
    status,filled,final:['filled','canceled','rejected'].includes(status)};
}
function request({x,a},{n=a.qty/2,price=1000000,status=n?'canceled':'rejected',late=false,at=120000,cause=n?'technical':null,delay=0}={}){
  let s=x.state;
  function step(type,t,fields){s=L.step(s,{type,t,id:'r'+t,...fields}).state;}
  step('sent',a.at,{command:a.id});
  const fill={...x.binding,order:a.id,tradeId:'exit-1-fill',price,qty:n};
  if(n&&!late)step('fill',at,fill);
  // Historical A1 partial-fill fixtures now explicitly model a venue cancel.
  // Pass cause:null for an unknown cause. Never synthesize this in the gate.
  const cancel=status==='canceled'&&cause?{order:a.id,account:a.account,instrument:a.instrument,
    at:at+1,by:cause==='technical'?'venue':'user',code:cause==='technical'?'ENGINE_ABORT':'USER_CANCEL'}:undefined;
  if(status!=='silent')step('order',at+5,{order:a.id,status,filled:status==='canceled'?n:undefined,cancel:delay?undefined:cancel});
  if(n&&late)step('fill',at+10,fill);
  if(delay)step('order',at+5+delay,{order:a.id,status,filled:n,cancel});
  at+=delay;
  const last=record(x,a,status,n);
  if(cancel)last.cancel=cancel;
  const cut={...x.binding,...(a.firstRequired?{conditional:[]}:{}),manual:false,cancelRequests:[],complete:true,instrumentWide:true,exclusive:true,foreignActivity:false,
    frozen:true,outboundPending:0,reduceOnlySupported:true,live:[],position:x.plan.side*(a.qty-n),
    orders:[...x.packets[0].data,last],fills:[...x.packets[1].data,...(n?[fill]:[])]};
  return {...x.binding,first:a.id,generation:a.generation,log:L.dump(s),now:at+100,
    firstCut:{...structuredClone(cut),asOf:at+20,received:at+30,version:'poll-3'},
    secondCut:{...structuredClone(cut),asOf:at+60,received:at+80,version:'poll-4'}};
}
function complete(x,r,b,price,at=180000){
  const fill={...x.binding,order:b.id,tradeId:'exit-2-fill',price,qty:b.qty};
  const events=[{...x.binding,type:'sent',id:b.id,t:b.at},{...fill,type:'fill',t:at}];
  const snapshot={...r.secondCut,asOf:at+1,received:at+2,version:'poll-5',position:0,
    orders:[...r.secondCut.orders,record(x,b,'filled',b.qty)],fills:[...r.secondCut.fills,fill]};
  return {events,snapshot,now:at+10};
}
module.exports={setup,request,complete};
