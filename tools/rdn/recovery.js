'use strict';
// Offline conservative cross-check at one coherent simulation cut.
// No side effects. Never replay pending.send as part of a restart.
// Driver supplies a NEW cut ID after each disconnect, and one complete,
// independently produced snapshot for that permit/account/symbol at that cut.
// Prices and quantities use integer ticks and lots. Fill IDs are venue trade IDs.
const L = require('./ledger');
const text=x=>typeof x==='string' && x.trim().length>0;
function inspectRecovery(journal,plan,scope,snapshot) {
  const hold=reason=>({status:'unverified',position:null,protected:0,net:null,
    reason,send:[],query:['position','orders','trades']});
  let s;
  try { s=L.restore(journal,plan); } catch { return hold('invalid_journal'); }
  if(s.legacy || s.incomplete) return hold('incomplete_journal');
  if(!journal.endsWith('\n')) return hold('incomplete_journal');
  if(!snapshot || snapshot.complete!==true || !scope ||
     ['cut','account','symbol','trigger','host'].some(k=>!text(scope[k]) || scope[k]!==snapshot[k]) ||
     !['exchange','broker'].includes(scope.host) || snapshot.permit!==plan.permit)
    return hold('missing_or_wrong_snapshot');
  const r=L.report(s), p=L.pending(s);
  if (s.conflict || r.status==='unreconciled' || p.send.length || p.query.length)
    return hold('unresolved_local_events');
  const actual=snapshot.fills;
  if(!Array.isArray(actual)||!Array.isArray(snapshot.openOrders)) return hold('incomplete_snapshot');
  const fills=s.journal.filter(e=>e.type==='fill');
  const byID=new Map(fills.map(f=>[f.id,f]));
  if(actual.length!==fills.length || actual.some(f=>{
    const known=byID.get(f?.id);
    if(!known || ['order','price','qty'].some(k=>known[k]!==f[k])) return true;
    byID.delete(f.id);
    return false;
  })) return hold('trades_differ');
  const position=fills.reduce((n,f)=>n+(f.order===plan.permit+':entry'?plan.side:-plan.side)*f.qty,0);
  if(!Number.isSafeInteger(position)||position!==snapshot.position) return hold('position_differs');
  const orders=snapshot.openOrders;
  if(!position){
    // A zero balance and an empty list cannot disprove an in-flight entry.
    // No-entry proofs need a separate final venue record, outside this model.
    if(r.status==='no_entry') return hold('entry_finality_unproven');
    if(orders.length || !['closed','no_entry'].includes(r.status)) return hold('not_final');
    return {status:'flat',position:0,protected:0,net:r.net,send:[],query:[]};
  }
  // This first version can certify only one active stop and a settled entry.
  const entry=s.orders.find(o=>o.kind==='entry');
  if(!entry || (entry.total===null && fills.filter(f=>f.order===entry.id)
      .reduce((n,f)=>n+f.qty,0)!==entry.qty)) return hold('entry_still_open');
  const stop=orders[0];
  const expected=s.commands.find(c=>c.id===s.active);
  if(orders.length!==1 || !stop || !expected || !expected.sent ||
     stop.id!==s.active || stop.status!=='active' || stop.reduceOnly!==true ||
     stop.side!==-plan.side || stop.price!==plan.stop || stop.remaining!==Math.abs(position) ||
     stop.qty!==expected.qty || r.protected!==Math.abs(position)/plan.qtyScale)
    return hold('stop_not_verified');
  return {status:'verified_at_cut',position:r.position,protected:r.protected,net:null,send:[],query:[]};
}
module.exports={inspectRecovery};
