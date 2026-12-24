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
function open(file){
  const db=new DatabaseSync(file);
  db.exec(`PRAGMA busy_timeout=5000; PRAGMA synchronous=FULL;
    CREATE TABLE IF NOT EXISTS permits(
     permit TEXT PRIMARY KEY, binding TEXT NOT NULL, plan TEXT NOT NULL,
     generation INTEGER NOT NULL DEFAULT 0, evidence TEXT, reservation TEXT);`);
  const get=db.prepare('SELECT * FROM permits WHERE permit=?');
  const install=db.prepare('INSERT INTO permits(permit,binding,plan) VALUES(?,?,?)');
  const advance=db.prepare('UPDATE permits SET generation=generation+1,evidence=? WHERE permit=? AND generation=? AND reservation IS NULL');
  const reserve=db.prepare('UPDATE permits SET reservation=? WHERE permit=? AND generation=? AND reservation IS NULL');
  function enroll(binding,plan){
    if(plan.permit!==binding.permit || plan.requireTradeId!==true)throw Error('wrong plan');
    install.run(plan.permit,JSON.stringify(canonical(binding)),JSON.stringify(L.create(plan).plan));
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
    const orders=packets.find(p=>p.kind==='orders').data;
    for(const o of orders){
      const c=state.commands.find(x=>x.id===o.id);
      if(!c||o.kind!==c.kind||o.price!==c.price)return hold('order_terms');
    }
    return {...a,permit:row.permit,account:identity.account,instrument:identity.instrument,
      incident:identity.incident,version:request.version,generation:row.generation,reduceOnly:true};
  }
  function claim(request,policy=current){
    // Commit the unique intent before returning it. Crash after commit means
    // reconcile only, even if the simulated send never happened.
    try{
      db.exec('BEGIN IMMEDIATE');
      const row=get.get(request.permit);
      let a=decide(row,request,policy);
      if(a.decision==='simulate_once'&&reserve.run(JSON.stringify(a),row.permit,row.generation).changes!==1)
        a=hold('lost_race');
      db.exec('COMMIT');
      return a;
    }catch{
      if(db.isTransaction)db.exec('ROLLBACK');
      return hold('invalid_or_busy');
    }
  }
  return {enroll,observe,claim,close:()=>db.close()};
}
// Called after the one permitted simulated intent. No retry path.
function reconcile(s,remote){
  const r=L.report(s);
  const qty=Number.isSafeInteger(remote?.position)?remote.position:null;
  const confirmed=remote?.settled===true&&remote?.matched===true&&qty!==null&&
    r.position===qty/s.plan.qtyScale&&r.status==='closed'&&qty===0;
  return confirmed?{status:'flat',remaining:0,blockNew:true}:
    {...hold('reconcile_only'),status:'review',remaining:qty};
}
module.exports={open,current,reconcile};
