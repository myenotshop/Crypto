'use strict';
// Transport is explicitly injected. No default network requests or installation.
function createBridge(send,clock,uuid){
 const states=new Map();let lastState=null;
 const key=b=>JSON.stringify([b.source,b.mode,b.tab,b.stream,b.symbol]);
 const clone=v=>JSON.parse(JSON.stringify(v));
 function sendNow(kind,payload){
   try{return Promise.resolve(send(kind,clone(payload)))}catch(e){return Promise.reject(e)}
 }
 function select(mark){
   const id=uuid(),k=key(mark.binding),s={id,mark:clone(mark),status:'pending',queued:[],failures:[],acks:new Map(),count:0,last:mark.binding.through};
   if(states.has(k))throw Error('Повторная идентичность выбора');
   if(states.size>=500)throw Error('Лимит пробного сеанса, перезапусти адаптер');
   states.set(k,s);lastState=s;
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
   }).catch(()=>{s.failures.push(e.seq);if(s.status==='acknowledged')s.status='degraded'});
 }
 function event(e){
   const s=states.get(key(e));
   if(!s)throw Error('Нет привязки события');
   if(e.seq!==s.last+1)throw Error('Нарушен порядок событий');
   s.last=e.seq;
   if(s.status==='failed')return;
   // Keep the first 500 provable. Later events only move the cursor, the server marks window_overflow.
   if(s.count>=500)return;
   s.count++;
   const copy=clone(e);
   if(s.status==='acknowledged'||s.status==='degraded')deliver(s,copy);
   else s.queued.push(copy);
 }
 function prepare(binding,fields,correctionOf){
   // Freeze the click in the same monotonic domain before requesting anything.
   const mark=clock(),s=binding&&states.get(key(binding));
   if(!s)throw Error('Нет активной зафиксированной пары');
   if(mark.origin!==s.mark.origin||mark.mono<s.mark.mono)throw Error('Сменился отсчёт');
   const payload={localId:s.id,selection:s.serverId??null,binding:clone(s.mark.binding),
     through:s.last,origin:mark.origin,mono:mark.mono,
     transport:s.status,client_acks:Object.fromEntries([...s.acks].filter(([seq])=>seq<=s.last)),failedSequences:s.failures.slice(),fields:clone(fields),requestId:uuid()};
   // Do not await selection acknowledgement or queued packets. The server decides eligibility.
   if(binding.streamStopped===true)payload.streamStopped=true;
   if(correctionOf!==undefined)payload.correctionOf=correctionOf;
   return JSON.stringify(payload);
 }
 function submit(frozen){return sendNow('decide',JSON.parse(frozen))}
 function decision(binding,fields){return submit(prepare(binding,fields))}
 return {select,event,decision,prepare,submit,lastBinding:()=>lastState?{...clone(lastState.mark.binding),through:lastState.last,streamStopped:true}:null};
}
if(typeof module!=='undefined')module.exports={createBridge};
