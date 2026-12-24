'use strict';
// Run the independent questions from SCR-005@3ff7d08 (retry.js --fixtures).
// Rebuild the initial reservation by replay. A fixture's later questions reuse
// the actual test DB, even when the fixture changes its incident label.
const {open}=require('./auto-a'),L=require('./ledger'),assert=require('node:assert/strict');
const items=JSON.parse(require('node:fs').readFileSync(process.argv[2],'utf8'));
const replay=(plan,events)=>events.reduce((s,e)=>L.step(s,e).state,L.create(plan));
const answer=[];
let group,db,a;
for(const f of items){
  const {plan,journal,incident,now,snaps,want}=f,{account,instrument,permit,side}=plan;
  const key=f.name.split(' ')[0],g=f.name+side;
  if(group!==g){
    db?.close();db=open(':memory:',{simulatedRetry:'A1'});group=g;
    const tag={account,instrument,incident,permit};
    const s=replay(plan,journal.slice(0,8)),t=s.t;
    const scope={...tag,cycle:'first',start:t,maxAge:250,routeFrozen:true,
      reserved:false,modelReduceOnly:true,outboundPending:0};
    const orders=s.commands.filter(c=>c.sent).map(({id,side,kind,price,qty,reduceOnly})=>{
      const o=s.orders.find(r=>r.id===id);
      return {...tag,id,side,kind,price,qty,reduceOnly,filled:o.kind==='entry'?100:0,
        status:o.kind==='entry'?'filled':o.status,final:true};
    });
    const fills=s.journal.filter(e=>e.type==='fill').map(({order,tradeId,qty,price})=>({...tag,order,tradeId,qty,price}));
    const packet=(asOf,version)=>[orders,fills,side*100].map((data,i)=>({...tag,
      cycle:'first',kind:['orders','fills','position'][i],data,asOf,received:asOf+1,
      version,complete:true,instrumentWide:true,exclusive:true,foreignActivity:false}));
    db.enroll(tag,plan);db.observe(permit,0,L.dump(s),scope,packet(t+1,'one'));
    a=db.claim({...tag,now:t+10,generation:1,version:'one',cycle:'first',recheck:packet(t+4,'two')});
    assert.equal(a.id,f.reserved[0].id);
  }
  const binding={account,instrument,incident,permit};
  const cuts=snaps.map(p=>({...binding,version:'v'+p.asOf,asOf:p.asOf,received:p.received,
    manual:false,cancelRequests:[],live:p.orders.filter(o=>o.status==='accepted'),complete:true,exclusive:!p.foreign,
    foreignActivity:p.foreign,instrumentWide:true,frozen:true,reduceOnlySupported:true,outboundPending:0,
    position:p.position,fills:p.fills.map(o=>({...binding,...o})),
    orders:p.orders.map(o=>({...binding,...o,price:o.kind==='entry'?plan.entry:o.kind==='protect'?plan.stop:null,
      final:['rejected','canceled','filled'].includes(o.status)}))}));
  // The adapter keeps the second reservation in SQLite, not in the first log.
  const split=journal.findIndex(e=>e.command==='P:exit:2');
  const s=replay(plan,split>=0?journal.slice(0,split):journal);
  const result=db.retry({...binding,first:a.id,generation:1,now,log:L.dump(s),firstCut:cuts[0],secondCut:cuts[1]},'A1');
  answer.push({key,side,want,actual:result.qty??'ждать',reason:result.reason??'A1'});
}
db?.close();
const differences=answer.filter(x=>x.want!==x.actual);
console.log(JSON.stringify({cases:new Set(items.map(x=>x.name)).size,questions:items.length,differences,answer},null,1));
assert.equal(answer.length,122);
// N3 requires explicit cause even after partial fills. A1 archives
// omitted it. Run again on the synthetic copy from enrich-n3.js.
const enriched=items.some(f=>f.journal.some(e=>e.cancel!==undefined));
assert.equal(differences.length,enriched?0:40);
assert.ok(differences.every(x=>x.actual==='ждать'&&x.reason==='cause_missing'));
