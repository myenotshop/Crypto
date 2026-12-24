'use strict';
// Only after an A reservation. One test database and a single coordinator with
// a monotonic simulation clock. No sender or third attempt. A2 never reserves.
const N=require('./n3'),L=require('./ledger'),{isDeepStrictEqual:same}=require('node:util');
const nat=x=>Number.isSafeInteger(x)&&x>=0, text=x=>typeof x==='string'&&x.trim()===x&&!!x;
const ids=['account','instrument','permit','incident'];
const bound=(x,a)=>ids.every(k=>text(x?.[k])&&x[k]===a[k]);
const hold=reason=>({decision:'hold',reason,alert:true,blockNew:true,query:['orders','position','fills']});
function usable(p,a,now,after){
  return bound(p,a)&&p.complete===true&&p.instrumentWide===true&&p.exclusive===true&&
    p.foreignActivity===false&&p.frozen===true&&p.outboundPending===0&&p.reduceOnlySupported===true&&
    Array.isArray(p.live)&&!p.live.length&&Array.isArray(p.orders)&&Array.isArray(p.fills)&&
    text(p.version)&&p.version!==a.initialVersion&&p.version!==a.version&&
    nat(p.asOf)&&nat(p.received)&&p.asOf>after&&p.received>=p.asOf&&
    nat(now)&&p.received<=now&&now-p.asOf<=250;
}
function records(order,a,qty,status){
  return bound(order,a)&&order.id===a.id&&order.qty===a.qty&&order.side===a.side&&
    order.reduceOnly===true&&order.kind==='exit'&&order.price===null&&
    order.final===true&&order.filled===qty&&order.status===status;
}
function trades(list,original,id,a){
  const prior=new Map(original.map(f=>[f.tradeId,f])),seen=new Set();
  let n=0;
  for(const f of list){
    if(!bound(f,a)||!text(f.tradeId)||seen.has(f.tradeId)||!nat(f.qty)||!f.qty||!nat(f.price)||!f.price)return null;
    seen.add(f.tradeId);
    if(prior.has(f.tradeId)){
      if(!same(prior.get(f.tradeId),f))return null;
      prior.delete(f.tradeId);
    }else if(f.order===id)n+=f.qty;
    else return null;
  }
  return prior.size||!nat(n)?null:n;
}
function decide(row,r,policy){
  if(!row?.reservation)return hold('no_first_intent');
  if(row.spent)return hold('retry_spent');
  const a=JSON.parse(row.reservation),plan=JSON.parse(row.plan),before=JSON.parse(row.evidence);
  if(a.firstRequired&&!a.dispatched)return hold('first_not_dispatched');
  if(!bound(r,a)||!bound(JSON.parse(row.binding),a)||a.id!==r.first||a.generation!==r.generation||
     a.side!==-plan.side||a.reduceOnly!==true||a.decision!=='simulate_once')return hold('identity');
  const s=L.restore(r.log,plan);
  if(s.incomplete||s.legacy||s.conflict||L.dump(s)!==r.log||
     !r.log.slice(r.log.indexOf('\n')+1).startsWith(before.log.slice(before.log.indexOf('\n')+1)))
    return hold('journal');
  const start=before.log.trimEnd().split('\n').length-1;
  const [send,...tail]=s.journal.slice(start);
  if(send?.type!=='sent'||send.command!==a.id||send.t!==a.at)return hold('missing_sent');
  let terminal=null,accepted=false;
  for(const e of tail){
    if(e.type==='time')continue;
    if(e.order!==a.id||!['order','fill'].includes(e.type))return hold('foreign_event');
    if(e.type==='fill')continue; // late receipt must still match the final filled quantity
    // An initial cancellation without the final size may be completed later.
    // A known total can never be changed or downgraded to an unknown one.
    if(terminal&&(e.status!==terminal.status||
       (terminal.filled!==undefined&&e.filled!==terminal.filled)))return hold('conflict');
    if(e.status==='accepted')accepted=true;
    if(['rejected','canceled'].includes(e.status))terminal=e;
  }
  if(!terminal||!s.stuck||!s.failed||L.pending(s).send.length)return hold('not_final');
  const n=terminal.status==='rejected'?0:terminal.filled;
  if(!nat(n)||n>=a.qty||
     (terminal.status==='rejected'&&accepted))return hold('ineligible');
  const denied=N.gate(a,r,tail,terminal);
  if(denied)return hold(denied);
  const q=a.qty-n,local=L.report(s);
  if(local.status!=='open'||local.protected!==0||local.position!==plan.side*q/plan.qtyScale)
    return hold('balance');
  const {firstCut:p,secondCut:b,now}=r;
  if(![p,b].every(c=>(!a.firstRequired&&c?.conditional===undefined||Array.isArray(c?.conditional)&&!c.conditional.length)&&c?.manual===false&&Array.isArray(c.cancelRequests)&&c.cancelRequests.length===0)||
    !usable(p,a,now,s.t)||!usable(b,a,now,p.received)||p.version===b.version||
    !same(p.orders,b.orders)||!same(p.fills,b.fills)||p.position!==b.position||
    p.position!==plan.side*q)return hold('unverified_or_changed');
  const orders=before.packets.find(x=>x.kind==='orders').data;
  if(!same(p.orders.slice(0,-1),orders)||!records(p.orders.at(-1),a,n,terminal.status))return hold('orders');
  const original=before.packets.find(x=>x.kind==='fills').data;
  if(trades(p.fills,original,a.id,a)!==n)return hold('fills');
  const localTrades=s.journal.filter(e=>e.type==='fill');
  if(localTrades.length!==p.fills.length||!localTrades.every(e=>p.fills.some(f=>
    f.tradeId===e.tradeId&&e.price===f.price&&e.order===f.order&&e.qty===f.qty)))return hold('mismatch');
  if(policy!=='A1')return hold('wait_for_owner');
  const id=a.id+':retry:1';
  if(s.commands.some(c=>c.id===id))return hold('collision');
  return {decision:'simulate_retry',account:a.account,instrument:a.instrument,permit:a.permit,
    incident:a.incident,first:a.id,id,qty:q,side:a.side,reduceOnly:true,at:now,
    version:b.version,initialVersion:p.version,until:b.asOf+250,alert:true,blockNew:true};
}
function attach(db,alerts,localPause,controls){
  db.exec(`CREATE TABLE IF NOT EXISTS retry_a1(
    permit TEXT PRIMARY KEY, record TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS retry_watermark(
      permit TEXT PRIMARY KEY, t INTEGER NOT NULL, log TEXT NOT NULL, frozen INTEGER NOT NULL)`);
  const get=db.prepare('SELECT p.*,r.record AS spent FROM permits p LEFT JOIN retry_a1 r ON p.permit=r.permit WHERE p.permit=?');
  const insert=db.prepare('INSERT INTO retry_a1(permit,record) VALUES (?,?)');
  const watermark=db.prepare('SELECT * FROM retry_watermark WHERE permit=?');
  const mark=db.prepare('INSERT OR REPLACE INTO retry_watermark VALUES(?,?,?,?)');
  const evidence=N.store(db);
  function pauseRetry(permit){
    try{
      db.exec('BEGIN IMMEDIATE');
      if(!get.get(permit)){db.exec('COMMIT');return {...hold('unknown_permit'),pauseSaved:false};}
      evidence.pause(permit);
      alerts.raise(get.get(permit),'review_required');
      db.exec('COMMIT');localPause.delete(permit);
      return {...hold('review_required'),pauseSaved:true};
    }catch{
      if(db.isTransaction)db.exec('ROLLBACK');
      localPause.add(permit);
      return {...hold('pause_not_saved'),pauseSaved:false};
    }
  }
  function retry(r,policy){
    try{
      db.exec('BEGIN IMMEDIATE');
      const row=get.get(r.permit);
      if(row?.reservation){
        if(controls.manual(row)||localPause.has(r.permit)||alerts.api.alertStatus(r.permit)?.reason==='review_required')evidence.pause(r.permit);
        row.veto=evidence.observe(r,JSON.parse(row.reservation));
      }
      // A newer conflicting observation cannot be forgotten by replaying the
      // originally reserved cut before dispatch.
      if(row?.spent&&!row.veto){
        const {intent,cut,log}=JSON.parse(row.spent);
        if(nat(r.now)&&r.now>intent.at&&(log!==r.log||
           [r.firstCut,r.secondCut].some(c=>!c||c.position!==cut.position||
            !same(c.orders,cut.orders)||!same(c.fills,cut.fills)||c.live?.length||
            !c.complete||!c.exclusive||c.outboundPending!==0))){
          evidence.pause(r.permit);row.veto=true;
        }
      }
      let result;
      const prev=watermark.get(r.permit);
      if(row?.spent)result=hold('retry_spent');
      else if(row?.veto)result=hold('review_required');
      else if(policy!=='A1')result=decide(row,r,policy);
      else if(prev?.frozen)result=hold('review_required');
      else if(prev&&(!nat(r.now)||r.now<=prev.t||
          !r.log.slice(r.log.indexOf('\n')+1).startsWith(prev.log.slice(prev.log.indexOf('\n')+1))||
          r.firstCut?.asOf<=prev.t))result=hold('stale_retry');
      else {
        result=decide(row,r,policy);
        if(row?.reservation&&nat(r.now)&&typeof r.log==='string'){
          const foreign=[r.firstCut,r.secondCut].some(c=>c?.foreignActivity===true);
          const frozen=foreign||result.reason==='cause_conflict'||['conflict','foreign_event','journal'].includes(result.reason);
          mark.run(r.permit,r.now,r.log,frozen?1:0);
        }
      }
      if(row?.veto)alerts.raise(row,'review_required');
      else if(policy==='A1'&&row?.reservation&&!row.spent){
        if(result.decision==='simulate_retry')alerts.raise(row,'reserved_unconfirmed');
        else if(result.reason!=='stale_retry')alerts.raise(row,prev?.frozen?'review_required':result.reason);
      }
      if(result.decision==='simulate_retry')
        insert.run(r.permit,JSON.stringify({intent:result,cut:r.secondCut,log:r.log}));
      db.exec('COMMIT');
      return result;
    }catch{if(db.isTransaction)db.exec('ROLLBACK');return hold('invalid_or_busy');}
  }
  // Required A1 final check immediately before simulated dispatch.
  // Compare an independent current read with the reserved one, consume once
  // even on uncertainty. Cannot cover a venue change AFTER this check.
  db.exec('CREATE TABLE IF NOT EXISTS n3_checked(permit TEXT PRIMARY KEY, result TEXT NOT NULL)');
  const checked=db.prepare('SELECT result FROM n3_checked WHERE permit=?');
  const saveCheck=db.prepare('INSERT INTO n3_checked VALUES(?,?)');
  function preflight(permit,current,now,currentLog){
    try{
      db.exec('BEGIN IMMEDIATE');
      const row=get.get(permit);
      if(!row?.spent||checked.get(permit)){
        db.exec('COMMIT');return hold(row?.spent?'already_checked':'not_reserved');
      }
      const {intent,cut,log}=JSON.parse(row.spent);
      const ok=!controls.manual(row)&&log===currentLog&&!localPause.has(permit)&&!evidence.blocked(permit)&&
        alerts.api.alertStatus(permit)?.reason!=='review_required'&&current?.asOf>intent.at&&now<=intent.until&&
        usable(current,JSON.parse(row.reservation),now,intent.at)&&current.manual===false&&
        Array.isArray(current.cancelRequests)&&!current.cancelRequests.length&&
        same({...current,asOf:cut.asOf,received:cut.received},cut);
      saveCheck.run(permit,ok?String(now):'review');
      alerts.raise(row,ok?'dispatch_unconfirmed':'review_required');
      db.exec('COMMIT');
      return ok?{...intent,at:now,decision:'simulate_dispatch'}:hold('position_or_control_changed');
    }catch{if(db.isTransaction)db.exec('ROLLBACK');return hold('invalid_or_busy');}
  }
  // The retry has a separate persisted journal. Never infer settlement from
  // a zero position, or attempt #3 from a rejection, timeout or partial.
  function settleRetry(permit,events,snap,now){
    try{
      db.exec('BEGIN IMMEDIATE');
      const row=get.get(permit);
      if(row?.spent&&(snap?.manual===true||snap?.foreignActivity===true||
          (snap?.cancelRequests!==undefined&&(!Array.isArray(snap.cancelRequests)||snap.cancelRequests.length))))
        evidence.pause(permit);
      const result=verifySettlement(permit,events,snap,now);
      if(row?.spent)alerts.raise(row,evidence.blocked(permit)?'review_required':
        result.status==='flat'?'flat_confirmed':'reconcile_required');
      db.exec('COMMIT');
      return result;
    }catch{
      if(db.isTransaction)db.exec('ROLLBACK');
      return {...hold('invalid_or_busy'),status:'review',remaining:null};
    }
  }
  function verifySettlement(permit,events,snap,now){
    const review=reason=>({...hold(reason),status:'review',remaining:null});
    try{
      const row=get.get(permit);
      if(!row?.spent)return review('not_reserved');
      const stamp=checked.get(permit)?.result;
      if(controls.manual(row)||stamp==='review'||localPause.has(permit)||evidence.blocked(permit)||snap?.manual!==false||
          (snap?.cancelRequests!==undefined&&(!Array.isArray(snap.cancelRequests)||snap.cancelRequests.length)))
        return review('dispatch_blocked');
      const {intent:a,cut}=JSON.parse(row.spent),first=JSON.parse(row.reservation);
      if(stamp===undefined)return review('missing_preflight');
      if((first.firstRequired||snap?.conditional!==undefined)&&
        (!Array.isArray(snap?.conditional)||snap.conditional.length))return review('conditional_orders_unknown_or_live');
      const sentAt=Number(stamp);
      if(!nat(sentAt)||sentAt<a.at||sentAt>a.until)return review('invalid_dispatch_time');
      if(!Array.isArray(events)||events.length<2||events[0].type!=='sent'||
         events[0].id!==a.id||events[0].t!==sentAt||!bound(events[0],a))return review('no_receipt');
      const deals=events.slice(1);let t=sentAt;
      for(const e of deals){
        if(e.type!=='fill'||e.order!==a.id||!bound(e,a)||!nat(e.t)||e.t<t)return review('unresolved');
        t=e.t;
      }
      if(!usable(snap,a,now,t)||snap.position!==0||[first.version,first.initialVersion].includes(snap.version)||
        !same(snap.orders.slice(0,-1),cut.orders)||!records(snap.orders.at(-1),a,a.qty,'filled')||
        trades(snap.fills,cut.fills,a.id,a)!==a.qty)return review('unconfirmed');
      const actual=snap.fills.filter(f=>f.order===a.id);
      if(new Set(deals.map(e=>e.tradeId)).size!==deals.length||deals.length!==actual.length||
         !deals.every(e=>actual.some(f=>f.tradeId===e.tradeId&&f.qty===e.qty&&f.price===e.price)))
        return review('fills_differ');
      return {status:'flat',remaining:0,blockNew:true};
    }catch{return review('invalid');}
  }
  return {retry,settleRetry,pauseRetry,preflight,...alerts.api};
}
module.exports={attach};
