'use strict';
// Local simulation vocabulary, NOT exchange codes. No inference from
// canceled, silence, price, a line on the chart or the quantity filled.
const {isDeepStrictEqual:same}=require('node:util');
function valid(c,a,limit){
  return c?.order===a.id&&c.account===a.account&&c.instrument===a.instrument&&
    c.by==='venue'&&['ENGINE_ABORT','MATCHING_RESTART'].includes(c.code)&&
    Number.isSafeInteger(c.at)&&a.at<c.at&&c.at<=limit&&
    same(Object.keys(c).sort(),['account','at','by','code','instrument','order']);
}
const cuts=r=>[r.firstCut,r.secondCut];
function veto(r){
  return r.manual===true||cuts(r).some(c=>c?.manual===true||c?.foreignActivity===true||
    (c?.cancelRequests!==undefined&&(!Array.isArray(c.cancelRequests)||c.cancelRequests.length))||
    c?.orders?.at?.(-1)?.manual===true);
}
// Remember adverse evidence even from an early, stale or incomplete snapshot.
// Replacing the snapshots later cannot erase it. A missing cause can arrive late.
function store(db){
  db.exec('CREATE TABLE IF NOT EXISTS n3_evidence(permit TEXT PRIMARY KEY, evidence TEXT, veto INTEGER NOT NULL)');
  const read=db.prepare('SELECT * FROM n3_evidence WHERE permit=?');
  const write=db.prepare('INSERT OR REPLACE INTO n3_evidence VALUES(?,?,?)');
  function pause(permit){
    write.run(permit,read.get(permit)?.evidence??null,1);
  }
  function observe(r,a){
    const prior=read.get(a.permit);
    if(prior?.veto)return true;
    let why=prior?.evidence?JSON.parse(prior.evidence):null;
    let bad=veto(r);
    function add(o,t){
      if(o?.cancel===undefined)return;
      const c=o.cancel;
      if(o.status!=='canceled'||!Number.isSafeInteger(t)||!valid(c,a,t)||(why&&!same(c,why)))bad=true;
      else why=c;
    }
    for(const s of cuts(r))if(Array.isArray(s?.orders))
      for(const o of s.orders)if(o?.id===a.id)add(o,s.asOf);
    try{
      for(const line of r.log.trimEnd().split('\n').slice(1)){
        const e=JSON.parse(line);
        if(e?.order===a.id&&e.type==='order')add(e,e.t);
      }
    }catch{bad=true;}
    if(bad||why)write.run(a.permit,why?JSON.stringify(why):null,bad?1:0);
    return bad;
  }
  return {observe,pause,blocked:permit=>!!read.get(permit)?.veto};
}
function gate(a,r,tail,t){
  const msgs=tail.filter(e=>e.type==='order'&&e.cancel!==undefined);
  const polls=cuts(r);
  if(t.status==='rejected')return msgs.length||polls.some(p=>p?.orders?.at?.(-1)?.cancel!==undefined)?
    'cause_conflict':null;
  if(!msgs.length)return 'cause_missing';
  const why=msgs[0].cancel;
  if(!msgs.every(e=>e.status==='canceled'&&valid(e.cancel,a,e.t)&&same(e.cancel,why)))
    return 'cause_conflict';
  if(!polls.every(p=>Array.isArray(p?.cancelRequests)&&!p.cancelRequests.length&&
       same(p?.orders?.at?.(-1)?.cancel,why)))return 'cause_unverified';
  return null;
}
module.exports={store,gate,veto};
