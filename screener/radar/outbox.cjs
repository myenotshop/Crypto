'use strict';
// Write before send. Acknowledged records may be safely replayed using the exact same body.
// Storage is per localhost origin, not shared with remote sites; user must explicitly retry.
// The result must echo the frozen request, not just acknowledge an arbitrary ID.
function verifyReceipt(raw,r){
 const p=JSON.parse(raw);
 const normalized=v=>Array.isArray(v)?v.map(normalized):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,normalized(v[k])])):v;
 const equal=(a,b)=>JSON.stringify(normalized(a))===JSON.stringify(normalized(b));
 if(!r||r.id!==p.requestId||!equal(r.binding,p.binding)||!equal(r.fields,p.fields)||r.through!==p.through||r.browser_decision!==p.mono||r.selection!==p.selection||r.local_id!==p.localId||r.transport!==p.transport||!['partial','observed_only','empty'].includes(r.coverage)||!Array.isArray(r.flags)||!Array.isArray(r.evidence)||!Array.isArray(r.missing)||(p.streamStopped===true&&(!r.flags.includes('stream_stopped')||r.coverage!=='partial')))throw Error('Ответ не совпадает с замороженной карточкой');
 if(r.correction_of!==p.correctionOf)throw Error('Не совпадает исходная карточка');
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
 // A rejected card and its replacement share one slot. Replace it atomically
 // before sending. Keep the previous rejected body until the receipt is verified.
 function read(slot){
   const value=storage.getItem(prefix+slot);
   if(value===null)return null;
   const entry=JSON.parse(value), wrapped=entry.version===2&&entry.slot===slot;
   const raw=wrapped?entry.raw:value,p=parse(raw);
   if(!wrapped&&slot!==p.requestId)throw Error('Неверный ключ карточки');
   return {slot,id:p.requestId,raw,fields:p.fields,symbol:p.binding.symbol,
           rejection:storage.getItem(rejectedPrefix+p.requestId)};
 }
 function list(){
   const found=[];
   for(let i=0;i<storage.length;i++){
     const key=storage.key(i);
     if(typeof key!=='string'||!key.startsWith(prefix)||key.startsWith(rejectedPrefix))continue;
     try{const item=read(key.slice(prefix.length));if(item)found.push(item)}catch{}
   }
   return found;
 }
 function put(raw){
   if(typeof raw!=='string'||raw.length>128000)throw Error('Слишком большая запись');
   const p=parse(raw),key=prefix+p.requestId,old=storage.getItem(key);
   if(old!==null&&old!==raw)throw Error('Ключ занят другой карточкой');
   if(old===null){if(list().length>=limit)throw Error('Хранилище ожидающих карточек заполнено');storage.setItem(key,raw)}
   if(storage.getItem(key)!==raw)throw Error('Не удалось подтвердить локальную запись');
   return p.requestId;
 }
 function stage(raw,source){
   const p=parse(raw);
   if(p.correctionOf!==undefined&&p.correctionOf!==source?.slot)throw Error('Не совпадает исходная карточка');
   if(!source)return put(raw);
   const current=read(source.slot);
   if(current?.raw===raw)return source.slot; // exact retry, including after reload
   if(!current||current.raw!==source.raw||!current.rejection||current.id===p.requestId)
     throw Error('Карточка уже изменена в другой вкладке. Проверь историю и очередь.');
   if(current.symbol!==p.binding.symbol)throw Error('Для другой пары создай новую карточку');
   if(raw.length>128000)throw Error('Слишком большая запись');
   const value=JSON.stringify({version:2,slot:source.slot,raw,previous:current.raw});
   storage.setItem(prefix+source.slot,value);
   if(storage.getItem(prefix+source.slot)!==value)throw Error('Не удалось сохранить исправление');
   storage.removeItem(rejectedPrefix+current.id);
   return source.slot;
 }
 // Serialize only local transitions. Network delays must not hold the lock.
 function locked(fn){
   if(typeof window==='undefined')return fn();
   if(!navigator.locks)throw Error('Браузер не поддерживает защиту записи между вкладками');
   return navigator.locks.request(prefix+'write',fn);
 }
 async function replay(raw,submit,source=null){
   const id=parse(raw).requestId;
   let slot;
   try{slot=await locked(()=>stage(raw,source))}
   catch(e){throw Object.assign(Error(e.message),{notSent:true})}
   try{
     const r=verifyReceipt(raw,await submit(raw));
     await locked(()=>{
       if(read(slot)?.raw!==raw)return;
       storage.removeItem(prefix+slot);
       storage.removeItem(rejectedPrefix+id);
     });
     return r;
   }catch(e){
     if(e.rejected===true&&e.requestId===id){
       await locked(()=>{
         if(read(slot)?.raw!==raw)return;
         storage.setItem(rejectedPrefix+id,e.message);
         if(storage.getItem(rejectedPrefix+id)!==e.message)throw Error('Нет подтверждения локального отказа');
       });
       e.canCorrect=true;
     }
     throw e;
   }
 }
 return {put,list,replay};
}
if(typeof module!=='undefined')module.exports={createOutbox,verifyReceipt};
