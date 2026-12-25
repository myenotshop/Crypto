'use strict';
// Transport is explicitly injected. No default network requests or installation.
function createBridge(send,clock,uuid){
 const states=new Map();
 const key=b=>JSON.stringify([b.source,b.mode,b.tab,b.stream,b.symbol]);
 const clone=v=>JSON.parse(JSON.stringify(v));
 function sendNow(kind,payload){
   try{return Promise.resolve(send(kind,clone(payload)))}catch(e){return Promise.reject(e)}
 }
 function select(mark){
   const id=uuid(),k=key(mark.binding),s={id,mark:clone(mark),status:'pending',queued:[],failures:[],acks:new Map(),count:0};
   if(states.has(k))throw Error('Повторная идентичность выбора');
   if(states.size>=500)throw Error('Лимит пробного сеанса, перезапусти адаптер');
   states.set(k,s);
   s.ready=sendNow('select',{localId:id,...s.mark}).then(r=>{
     if(s.status==='failed')return false;
     if(!r||typeof r.selection!=='string'||!r.selection)throw Error('Нет сохранённого выбора');
     s.serverId=r.selection;s.status='acknowledged';
     // Never interpret queue delivery as earlier than request ingress.
     for(const e of s.queued.splice(0))deliver(s,e);
     return true;
   }).catch(()=>{s.status='failed';s.queued.length=0;return false});
 }
 function deliver(s,e){
   sendNow('observe',{localId:s.id,selection:s.serverId,event:e}).then(r=>{
     if(!r||r.seq!==e.seq||typeof r.token!=='string'||!/^[0-9a-f]{64}$/.test(r.token))throw Error('Нет квитанции');
     s.acks.set(e.seq,r.token);
   }).catch(()=>s.failures.push(e.seq));
 }
 function event(e){
   const s=states.get(key(e));
   if(!s)throw Error('Нет привязки события');
   if(s.status==='failed')return;
   if(++s.count>500){s.status='failed';s.queued.length=0;throw Error('Переполнение окна наблюдений')}
   const copy=clone(e);
   if(s.status==='acknowledged')deliver(s,copy);
   else if(s.queued.length<500)s.queued.push(copy);
   else{s.status='failed';s.queued.length=0;throw Error('Переполнение очереди выбора')}
 }
 function decision(binding,fields){
   // Freeze the click in the same monotonic domain before requesting anything.
   const mark=clock(),s=binding&&states.get(key(binding));
   if(!s)throw Error('Нет активной зафиксированной пары');
   if(mark.origin!==s.mark.origin||mark.mono<s.mark.mono)throw Error('Сменился отсчёт');
   const payload={localId:s.id,selection:s.serverId??null,binding:clone(s.mark.binding),
     through:binding.through,origin:mark.origin,mono:mark.mono,
     transport:s.status,client_acks:Object.fromEntries([...s.acks].filter(([seq])=>seq<=binding.through)),failedSequences:s.failures.slice(),fields:clone(fields),requestId:uuid()};
   // Do not await selection acknowledgement or queued packets. The server decides eligibility.
   return sendNow('decide',payload);
 }
 return {select,event,decision};
}
if(typeof module!=='undefined')module.exports={createBridge};
