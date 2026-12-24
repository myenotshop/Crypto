'use strict';
// Offline A/B experiment only. No sender, no clock, no automatic fallback.
const L = require('./ledger');
const uint = n => Number.isSafeInteger(n) && n >= 0;
const text = s => typeof s==='string' && s.trim().length>0;
const hold = reason => ({decision:'hold',reason,blockNew:true,alert:true});
const identity=['account','instrument','permit','incident','cycle'];
const matches=(a,b,keys)=>keys.every(k=>a?.[k]===b?.[k]);
function evaluate(s,scope,packets,now,mode,approval=null){
  if (!['A','B'].includes(mode)) return hold('choose_branch');
  if (!scope || !identity.every(k=>text(scope[k])) || scope.permit!==s.plan.permit ||
      !uint(now) || !uint(scope.start) || !uint(scope.maxAge) || !s.plan.requireTradeId ||
      scope.modelReduceOnly!==true || s.t>now) return hold('scope');
  const report=L.report(s);
  if (report.status!=='open' || !s.failed || s.stuck || report.protected!==0 ||
      s.conflict || s.incomplete || s.legacy) return hold('not_unprotected_open');
  if(!Array.isArray(packets)||packets.length!==3) return hold('incomplete');
  const byKind=new Map();
  for(const p of packets){
    if(!p || !matches(p,scope,identity) || !['orders','fills','position'].includes(p.kind) ||
        byKind.has(p.kind) || !text(p.version) || p.complete!==true ||
        !uint(p.asOf) || !uint(p.received) || p.asOf<Math.max(scope.start,s.t) ||
        p.received<p.asOf || p.received>now || now-p.asOf>scope.maxAge ||
        p.version!==packets[0].version || p.asOf!==packets[0].asOf) return hold('snapshot');
    byKind.set(p.kind,p.data);
  }
  const orders=byKind.get('orders'), fills=byKind.get('fills'), position=byKind.get('position');
  if (!Number.isSafeInteger(position) || position*s.plan.side<=0 ||
      position/s.plan.qtyScale!==report.position || !Array.isArray(orders) ||
      !Array.isArray(fills)) return hold('position');
  const expected=new Map(s.journal.filter(e=>e.type==='fill').map(e=>[e.tradeId,e]));
  for(const f of fills){
    if(!text(f?.tradeId) || !matches(f,expected.get(f.tradeId),['tradeId','order','price','qty']))
      return hold('trade_differs');
    expected.delete(f.tradeId);
  }
  if(expected.size) return hold('trades_missing');
  // The simulator supplies definitive terminal records, not mere absence
  // from the list of open orders. No other intent may still be in flight.
  const sent=new Map(s.commands.filter(c=>c.sent).map(c=>[c.id,c]));
  if(sent.size!==orders.length) return hold('orders_missing');
  let failedRepair=false,endedFirst=false;
  for(const o of orders){
    const c=sent.get(o?.id), local=s.orders.find(a=>a.id===o?.id);
    if(!c || !local || !matches(c,o,['qty','side','reduceOnly']) ||
        o.final!==true || !uint(o.filled) ||
        o.filled!==local.fills.reduce((n,f)=>n+f[0],0)) return hold('order_differs');
    const status=o.filled===c.qty?'filled':local.status;
    if(status!==o.status || !['filled','canceled','rejected'].includes(status) ||
       (status==='canceled' && local.total!==o.filled) ||
       (status==='rejected' && o.filled!==0))return hold('order_not_final');
    if(local.kind==='exit'&&!local.early)return hold('prior_emergency');
    if(local.early)endedFirst=true;
    if(local.repair && ['rejected','canceled'].includes(status))failedRepair=true;
    sent.delete(o.id);
  }
  const todo=L.pending(s);
  if(!failedRepair || !endedFirst || sent.size || todo.send.length!==1 || todo.query.some(
    id=>!orders.some(o=>o.id===id && o.final)))return hold('not_ready');
  const c=todo.send[0];
  if(c.kind!=='exit'||c.sent||c.reduceOnly!==true||c.qty!==Math.abs(position)||
     c.side!==-s.plan.side)return hold('wrong_candidate');
  if(mode==='B' && (!approval || approval.confirmed!==true ||
    !matches(approval,scope,identity) || approval.id!==c.id || approval.qty!==c.qty ||
    approval.side!==c.side || approval.version!==packets[0].version ||
    !uint(approval.at) || approval.at<Math.max(...packets.map(p=>p.received)) ||
    approval.at>now))return hold('await_exact_confirmation');
  return {decision:'simulate_once',id:c.id,qty:c.qty,side:c.side,blockNew:true,alert:true};
}
module.exports={evaluate};
