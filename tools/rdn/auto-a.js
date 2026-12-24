'use strict';
// Reversible selection for the offline harness only. No sender, exchange or keys.
// A permit is unique across accounts, instruments, restarts and incidents in this DB.
// The single simulation coordinator owns enrollment, event order and current cut.
// Competing consumers only see claim(). No correctness claim for multiple databases.
const {DatabaseSync}=require('node:sqlite');
const {isDeepStrictEqual:same}=require('node:util');
const L=require('./ledger'), {evaluate}=require('./exit-policy');
const current=Object.freeze({mode:'A',simulation:true,maxAge:250});
const word=x=>typeof x==='string'&&x.length>0&&x.trim()===x;
const integer=x=>Number.isSafeInteger(x)&&x>=0;
const hold=reason=>({decision:'hold',reason,blockNew:true,alert:true,query:['orders','fills','position']});
const ids=['account','instrument','incident','permit'];
function canonical(binding){
  if(!ids.every(k=>word(binding?.[k])))throw Error('invalid binding');
  return Object.fromEntries(ids.map(k=>[k,binding[k]]));
}
function open(file,options={}){
  const db=new DatabaseSync(file);
  db.exec(`PRAGMA busy_timeout=5000; PRAGMA synchronous=FULL;
    CREATE TABLE IF NOT EXISTS permits(
     permit TEXT PRIMARY KEY, binding TEXT NOT NULL, plan TEXT NOT NULL,
     generation INTEGER NOT NULL DEFAULT 0, evidence TEXT, reservation TEXT);`);
  // Per-account hold applies even if a client reopens without A1 enabled.
  const outbox=require('./alerts-r4').attach(db);
  const controls=require('./control-p3').attach(db,outbox);
  const localPause=new Set();
  const get=db.prepare('SELECT * FROM permits WHERE permit=?');
  const install=db.prepare('INSERT INTO permits(permit,binding,plan) VALUES(?,?,?)');
  const advance=db.prepare('UPDATE permits SET generation=generation+1,evidence=? WHERE permit=? AND generation=? AND reservation IS NULL');
  const reserve=db.prepare('UPDATE permits SET reservation=? WHERE permit=? AND generation=? AND reservation IS NULL');
  function enroll(binding,plan){
    if(plan.permit!==binding.permit || plan.requireTradeId!==true||plan.account!==binding.account||plan.instrument!==binding.instrument)throw Error('wrong plan');
    db.exec('BEGIN IMMEDIATE');
    try{
      if(localPause.size||controls.read(binding.account).blockNew)throw Error('entry_blocked');
      install.run(plan.permit,JSON.stringify(canonical(binding)),JSON.stringify(L.create(plan).plan));
      db.exec('COMMIT');controls.remember(binding.account);
    }catch(e){if(db.isTransaction)db.exec('ROLLBACK');throw e;}
  }
  // Only install from the coordinator, never accept a caller-provided derived state.
  // A newer incomplete cut invalidates the previous generation as well.
  function observe(permit,expected,log,scope,packets){
    const row=get.get(permit);
    if(!row || row.generation!==expected || row.reservation!==null)return false;
    let valid=true;
    if(row.evidence){
      const old=JSON.parse(row.evidence);
      // A gap or rewind requires intervention. Never revive an old snapshot by
      // increasing the local generation number or renaming the poll.
      valid=old.valid===true&&Array.isArray(packets)&&Array.isArray(old.packets)&&
        old.packets.length===3&&packets.length===3&&
        packets.every(p=>integer(p?.asOf)&&old.packets.every(o=>integer(o?.asOf)&&
            p.asOf>o.asOf&&p.version!==o.version))&&
        typeof log==='string'&&typeof old.log==='string'&&
        log.slice(log.indexOf('\n')+1).startsWith(old.log.slice(old.log.indexOf('\n')+1));
    }
    const record=JSON.stringify({log,scope,packets,valid});
    return advance.run(record,permit,expected).changes===1;
  }
  function decide(row,request,policy){
    if(!row||!row.evidence||row.generation!==request.generation)return hold('stale_generation');
    if(row.reservation!==null)return hold('already_reserved');
    if(policy?.simulation!==true||policy.mode!=='A'||policy.maxAge!==current.maxAge)return hold('inactive');
    const {log,scope,packets,valid}=JSON.parse(row.evidence);
    if(!valid)return hold('rewind');
    const identity=JSON.parse(row.binding),plan=JSON.parse(row.plan);
    if(!same(identity,canonical(scope))||!same(identity,canonical(request))||
       scope.cycle!==request.cycle||!word(request.cycle)||scope.maxAge!==policy.maxAge||
       !integer(request.now)||!integer(scope.start))return hold('binding');
    const state=L.restore(log,plan);
    if(state.incomplete||state.legacy||L.dump(state)!==log||!same(state.plan,plan))return hold('journal');
    if(!Array.isArray(packets)||packets.length!==3||packets.some(p=>!p||p.version!==request.version)||
       !word(request.version))return hold('version');
    // Canceled/unknown acknowledgements after definitive refusal, and a refusal
    // following acceptance, are inconsistent even when the remote position agrees.
    const history=new Map();
    for(const e of state.journal){
      if(e.type!=='order')continue;
      const prev=history.get(e.order);
      if((prev==='rejected'&&e.status!=='rejected')||
          (prev==='canceled'&&e.status!=='canceled')||
          (prev==='accepted'&&e.status==='rejected'))return hold('inconsistent_ack');
      if(e.status!=='unknown')history.set(e.order,e.status);
    }
    const a=evaluate(state,scope,packets,request.now,policy.mode);
    if(a.decision!=='simulate_once')return hold(a.reason);
    // A second independent simulated poll after receipt of the first.
    // Missing evidence is a hold, including an equal-sized replacement position.
    const again=request.recheck;
    if(!Array.isArray(again)||again.length!==3||again.some(p=>!p||
        p.asOf<=Math.max(...packets.map(q=>q.received))||p.version===request.version||
        !same(p.data,packets.find(q=>q.kind===p.kind)?.data)))return hold('changed_before_claim');
    const checked=evaluate(state,scope,again,request.now,policy.mode);
    if(checked.decision!=='simulate_once'||checked.id!==a.id||checked.qty!==a.qty||
        checked.side!==a.side)return hold('recheck_failed');
    const orders=packets.find(p=>p.kind==='orders').data;
    for(const o of orders){
      const c=state.commands.find(x=>x.id===o.id);
      if(!c||o.kind!==c.kind||o.price!==c.price)return hold('order_terms');
    }
    return {...checked,at:request.now,permit:row.permit,account:identity.account,instrument:identity.instrument,
      incident:identity.incident,version:again[0].version,initialVersion:request.version,generation:row.generation,reduceOnly:true};
  }
  function claim(request,policy=current){
    // Commit the unique intent before returning it. Crash after commit means
    // reconcile only, even if the simulated send never happened.
    try{
      db.exec('BEGIN IMMEDIATE');
      const row=get.get(request.permit);
      // Only an explicit takeover of this permit stops an emergency exit.
      // The account lock blocks fresh enrollment, not protection of other positions.
      let a=controls.manual(row)||localPause.has(request.permit)||outbox.api.alertStatus(request.permit)?.reason==='review_required'?
        hold('review_required'):decide(row,request,policy);
      if(a.decision==='simulate_once'&&options.verifyFirst===true)a.firstRequired=true;
      if(a.decision==='simulate_once'&&reserve.run(JSON.stringify(a),row.permit,row.generation).changes!==1)
        a=hold('lost_race');
      db.exec('COMMIT');
      return a;
    }catch{
      if(db.isTransaction)db.exec('ROLLBACK');
      return hold('invalid_or_busy');
    }
  }
  // P3 boundary for the first simulated send. A reservation alone is not
  // permission to replay a command. Recheck the unchanged journal and a new
  // instrument-wide observation within the reservation lifetime.
  db.exec('CREATE TABLE IF NOT EXISTS p3_first(permit TEXT PRIMARY KEY, result TEXT NOT NULL)');
  const firstChecked=db.prepare('SELECT result FROM p3_first WHERE permit=?');
  const consume=db.prepare('INSERT INTO p3_first VALUES(?,?)');
  function dispatchFirst(permit,log,packets,now){
    try{
      db.exec('BEGIN IMMEDIATE');
      const row=get.get(permit);
      if(!row?.reservation||firstChecked.get(permit)){
        db.exec('COMMIT');return hold('missing_or_spent');
      }
      const a=JSON.parse(row.reservation),original=JSON.parse(row.evidence);
      const ok=!controls.manual(row)&&!localPause.has(permit)&&
        !outbox.api.alertStatus(permit)&&integer(now)&&now>a.at&&now<=a.until&&
        log===original.log&&Array.isArray(packets)&&packets.length===3&&
        packets.every(p=>p?.instrumentWide===true&&p.exclusive===true&&p.foreignActivity===false&&p.asOf>a.at&&p.received<=now&&p.version!==a.initialVersion&&
          p.version!==a.version&&Array.isArray(p.conditional)&&p.conditional.length===0&&p.manual===false&&p.cancelRequests?.length===0&&Array.isArray(p.cancelRequests)&&
          same(p.data,original.packets.find(c=>c.kind===p.kind)?.data))&&
        evaluate(L.restore(log,JSON.parse(row.plan)),original.scope,packets,now,'A').decision==='simulate_once';
      consume.run(permit,ok?String(now):'review');
      if(!ok)outbox.raise(row,'review_required');
      else {
        a.reservedAt=a.at;a.at=now;a.dispatched=true;
        db.prepare('UPDATE permits SET reservation=? WHERE permit=?').run(JSON.stringify(a),permit);
      }
      db.exec('COMMIT');
      return ok?{...a,decision:'simulate_dispatch',sentAt:now}:hold('control_or_position_changed');
    }catch{if(db.isTransaction)db.exec('ROLLBACK');return hold('invalid_or_busy');}
  }
  // The incident must have a persisted intent. Simulated venue supplies a
  // fresh, terminal observation after execution. An unverified zero is unknown.
  function reconcile(permit,log,remote,now){
    const review=reason=>({...hold(reason),status:'review',remaining:null});
    try{
      const row=get.get(permit);
      if(!row?.reservation)return review('missing_reservation');
      if(remote?.foreignActivity===true||remote?.manual===true||remote?.cancelRequests?.length){
        if(retry.pauseRetry)retry.pauseRetry(permit);
        else outbox.raise(row,'review_required');
        return review('manual_or_foreign');
      }
      if(controls.manual(row)||localPause.has(permit)||outbox.api.alertStatus(permit)?.reason==='review_required')return review('review_required');
      const a=JSON.parse(row.reservation),plan=JSON.parse(row.plan);
      if(a.firstRequired&&!a.dispatched)return review('first_not_dispatched');
      if((a.firstRequired||remote?.conditional!==undefined)&&
         (!Array.isArray(remote?.conditional)||remote.conditional.length))return review('conditional_orders_unknown_or_live');
      const old=JSON.parse(row.evidence);
      if(!same(canonical(remote),canonical(a))||!integer(now)||!integer(remote.asOf)||
          remote.asOf>now||now-remote.asOf>current.maxAge||!word(remote.version)||
          remote.version===a.version||remote.version===a.initialVersion||
          remote.instrumentWide!==true||remote.exclusive!==true||remote.foreignActivity!==false||
          remote.complete!==true||remote.outboundPending!==0||
          !Array.isArray(remote.live)||remote.live.length)return review('not_settled');
      const s=L.restore(log,plan);
      if(s.incomplete||s.legacy||L.dump(s)!==log||s.t>remote.asOf||
          !log.slice(log.indexOf('\n')+1).startsWith(old.log.slice(old.log.indexOf('\n')+1)))
        return review('journal');
      const sends=s.journal.filter(e=>e.type==='sent'&&e.command===a.id);
      const o=remote.finalOrder;
      if(!same(canonical(o),canonical(a))||sends.length!==1||sends[0].t!==a.at||o?.id!==a.id||o.qty!==a.qty||
         o.side!==a.side||o.reduceOnly!==true||o.status!=='filled'||o.filled!==a.qty)
        return review('exit_unconfirmed');
      const trades=new Map(s.journal.filter(e=>e.type==='fill').map(e=>[e.tradeId,e]));
      if(!Array.isArray(remote.fills))return review('fills_absent');
      for(const f of remote.fills){
        const known=trades.get(f.tradeId);
        if(!same(canonical(f),canonical(a))||!known||known.qty!==f.qty||known.order!==f.order||known.price!==f.price)
          return review('fill_mismatch');
        trades.delete(f.tradeId);
      }
      const r=L.report(s);
      if(trades.size||remote.position!==0||r.position!==0||r.status!=='closed'||
         L.pending(s).send.length||L.pending(s).query.length)return review('incomplete');
      return {status:'flat',remaining:0,blockNew:true};
    }catch{return review('invalid_snapshot');}
  }
  const retry=options.simulatedRetry==='A1'?require('./retry-a1').attach(db,outbox,localPause,controls):{};
  return {enroll,observe,claim,dispatchFirst,reconcile,...controls.api,...retry,close:()=>db.close()};
}
module.exports={open,current};
