'use strict';
// Write before send. Acknowledged records may be safely replayed using the exact same body.
// Storage is per localhost origin, not shared with remote sites; user must explicitly retry.
// The result must echo the frozen request, not just acknowledge an arbitrary ID.
function verifyReceipt(raw,r){
 const p=JSON.parse(raw);
 const normalized=v=>Array.isArray(v)?v.map(normalized):v&&typeof v==='object'?Object.fromEntries(Object.keys(v).sort().map(k=>[k,normalized(v[k])])):v;
 const equal=(a,b)=>JSON.stringify(normalized(a))===JSON.stringify(normalized(b));
 if(!r||r.id!==p.requestId||!equal(r.binding,p.binding)||!equal(r.fields,p.fields)||r.through!==p.through||r.browser_decision!==p.mono||r.selection!==p.selection||r.local_id!==p.localId||r.transport!==p.transport||!['partial','observed_only','empty'].includes(r.coverage)||!Array.isArray(r.flags)||!Array.isArray(r.evidence)||!Array.isArray(r.missing)||(p.streamStopped===true&&(!r.flags.includes('stream_stopped')||r.coverage!=='partial')))throw Error('Ответ не совпадает с замороженной карточкой');
 return r;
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
