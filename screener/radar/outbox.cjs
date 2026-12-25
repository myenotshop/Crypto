'use strict';
// Write before send. Acknowledged records may be safely replayed using the exact same body.
// Storage is per localhost origin, not shared with remote sites; user must explicitly retry.
function createOutbox(storage,{prefix='enot.fixture.pending.v1.',limit=100}={}){
 const parse=raw=>{const p=JSON.parse(raw);if(!p||typeof p.requestId!=='string'||!/^[A-Za-z0-9_-]{1,80}$/.test(p.requestId)||p.binding?.mode!=='fixture')throw Error('Неверная карточка');return p};
 const list=()=>{
   const found=[];
   for(let i=0;i<storage.length;i++){const key=storage.key(i);if(typeof key!=='string'||!key.startsWith(prefix))continue;
     const raw=storage.getItem(key);if(raw===null)continue;
     try{const p=parse(raw);if(key===prefix+p.requestId)found.push({id:p.requestId,raw,fields:p.fields,symbol:p.binding.symbol})}catch{}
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
   const r=await submit(raw);
   if(!r||r.id!==id)throw Error('Не подтверждён идентификатор записи');
   remove(raw);return r;
 }
 return {put,remove,list,replay};
}
if(typeof module!=='undefined')module.exports={createOutbox};
