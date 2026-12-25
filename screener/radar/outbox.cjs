'use strict';
// Write before send. Acknowledged records may be safely replayed using the exact same body.
// Storage is per localhost origin, not shared with remote sites; user must explicitly retry.
// The result must echo the frozen request, not just acknowledge an arbitrary ID.
function verifyReceipt(raw,r){
 const p=JSON.parse(raw);
 const normalized=v=>Array.isArray(v)?v.map(normalized):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,normalized(v[k])])):v;
 const equal=(a,b)=>JSON.stringify(normalized(a))===JSON.stringify(normalized(b));
 if(!r||r.id!==p.requestId||!equal(r.binding,p.binding)||!equal(r.fields,p.fields)||r.through!==p.through||r.browser_decision!==p.mono||r.selection!==p.selection||r.local_id!==p.localId||r.transport!==p.transport||!['partial','observed_only','empty'].includes(r.coverage)||!Array.isArray(r.flags)||!Array.isArray(r.evidence)||!Array.isArray(r.missing)||(p.streamStopped===true&&(!r.flags.includes('stream_stopped')||r.coverage!=='partial')))throw Error('Ответ не совпадает с замороженной карточкой');
 if(!equal(r.failed_sequences,p.failedSequences)||!windowMatches(p,r))throw Error('Ответ противоречит замороженному окну');
 return r;
}
// Recompute everything the frozen request determines. Only server_restart and the reasons are the server's word.
// Server nanoseconds are not compared: above 2^53 JSON numbers lose precision here. audit_ledger.py checks them.
const WINDOW=500,REASONS=['missing','server_restart','durability_unknown','equal_time','late','client_ack_unknown','client_ack_invalid'];
function windowMatches(p,r){
 const start=p.binding.through,through=p.through,known=p.selection!==null,acks=p.client_acks;
 if(![start,through].every(Number.isSafeInteger)||start<0||through<start||!acks||!Array.isArray(p.failedSequences))return false;
 const end=Math.min(through,start+WINDOW),over=through>end,seen=new Set();
 const fresh=n=>Number.isSafeInteger(n)&&!seen.has(n)&&!!seen.add(n);
 const tail=r.untracked;
 if(over?!(tail&&tail.from===end+1&&tail.to===through&&Object.keys(tail).length===2):tail!==undefined)return false;
 for(const e of r.evidence){
   const v=e?.event,t=v?.tick;
   if(!known||!fresh(e.seq)||e.seq<=start||e.seq>end||!Object.hasOwn(acks,e.seq)||v?.seq!==e.seq||
      !['source','mode','tab','stream','symbol'].every(k=>v[k]===p.binding[k])||
      t?.origin!==p.origin||!Number.isFinite(t.received)||t.received<0||t.received!==e.browser_received||!(t.received<p.mono))return false;
 }
 for(const m of r.missing){
   if(!m||!fresh(m.seq)||m.seq<=start||m.seq>start+WINDOW)return false;
   if(m.seq>through?!known||m.reason!=='cursor_conflict':m.seq>end||(known?!REASONS.includes(m.reason):m.reason!=='selection_unknown'))return false;
   if(m.reason==='client_ack_unknown'&&Object.hasOwn(acks,m.seq)||m.reason==='client_ack_invalid'&&!Object.hasOwn(acks,m.seq))return false;
 }
 if([...seen].filter(n=>n<=end).length!==end-start)return false;
 const flags=new Set(r.flags),expected={selection_unknown:!known,stream_stopped:p.streamStopped===true,window_overflow:over,
   transport_incomplete:known&&(['failed','degraded'].includes(p.transport)||p.failedSequences.length>0)};
 if(flags.has('server_restart')&&r.evidence.length)return false;
 if(r.missing.some(m=>m.reason==='server_restart'&&!flags.has('server_restart')))return false;
 if(flags.size!==r.flags.length||Object.entries(expected).some(([k,v])=>flags.has(k)!==v)||
    r.flags.some(f=>typeof f!=='string'||!Object.hasOwn(expected,f)&&!(known&&f==='server_restart')))return false;
 return r.coverage===(r.flags.length||r.missing.length?'partial':r.evidence.length?'observed_only':'empty');
}
function createOutbox(storage,{prefix='enot.fixture.pending.v1.',limit=100}={}){
 const parse=raw=>{const p=JSON.parse(raw);if(!p||typeof p.requestId!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(p.requestId)||p.binding?.mode!=='fixture')throw Error('Неверная карточка');return p};
 const rejectedPrefix=prefix+"rejected.";
 const list=()=>{
   const found=[];
   for(let i=0;i<storage.length;i++){const key=storage.key(i);if(typeof key!=='string'||!key.startsWith(prefix)||key.startsWith(rejectedPrefix))continue;
     const raw=storage.getItem(key);if(raw===null)continue;
     try{const p=parse(raw);if(key===prefix+p.requestId)found.push({id:p.requestId,raw,fields:p.fields,symbol:p.binding.symbol,rejection:storage.getItem(rejectedPrefix+p.requestId)})}catch{}
   }
   return found;
 };
 function put(raw){
   if(typeof raw!=='string'||raw.length>128000)throw Error('Слишком большая запись');
   const p=parse(raw),key=prefix+p.requestId,old=storage.getItem(key);
   if(old!==null&&old!==raw)throw Error('Ключ занят другой карточкой');
   if(old===null){if(list().length>=limit)throw Error('Хранилище ожидающих карточек заполнено');storage.setItem(key,raw)}
   if(storage.getItem(key)!==raw)throw Error('Не удалось подтвердить локальную запись');
   return p.requestId;
 }
 function remove(raw){
   const p=parse(raw),key=prefix+p.requestId;
   if(storage.getItem(key)===raw)storage.removeItem(key);
 }
 async function replay(raw,submit){
   const id=put(raw);
   try{
     const r=verifyReceipt(raw,await submit(raw));remove(raw);return r;
   }catch(e){
     if(e.rejected===true&&e.requestId===id){
       storage.setItem(rejectedPrefix+id,e.message);
       if(storage.getItem(rejectedPrefix+id)!==e.message)throw Error("Нет подтверждения локального отказа");
       e.canCorrect=true;
     }
     throw e;
   }
 }
 function archive(raw){
   const p=parse(raw);
   if(storage.getItem(rejectedPrefix+p.requestId)===null)throw Error("Нет окончательного отказа");
   // The original frozen request remains in the server rejection journal; local copy can be removed only explicitly.
   remove(raw);storage.removeItem(rejectedPrefix+p.requestId);
 }
 return {put,remove,list,replay,archive};
}
if(typeof module!=='undefined')module.exports={createOutbox,verifyReceipt};
