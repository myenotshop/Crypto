'use strict';
// This script is served ONLY by integration_app. All market input is synthetic.
let fixtureSocket;
if(typeof window!=='undefined')globalThis.WebSocket=class{constructor(){fixtureSocket=this}send(){}close(){}};
const observer=typeof window==='undefined'?null:createBridge(createTransport((...a)=>fetch(...a)),()=>({origin:performance.timeOrigin,mono:performance.now()}),()=>crypto.randomUUID());
// Standalone card lifecycle: retry the exact frozen click; explicit new card clears it.
function cardController(bridge,readBinding,onChange,outbox=null){
 let frozen=null,busy=false,saved=false;
 async function submit(fields){
   if(busy||saved)return;
   busy=true;onChange({busy,saved,frozen});
   try{
     if(!frozen)frozen=bridge.prepare(readBinding(),fields);
     onChange({busy,saved,frozen});
     let result=await (outbox?outbox.replay(frozen,bridge.submit):bridge.submit(frozen));saved=true;onChange({busy:false,saved,frozen,result});
     return result;
   }catch(e){onChange({busy:false,saved,frozen,error:e.message});}
   finally{busy=false}
 }
 function fresh(){if(busy||frozen&&!saved)return false;frozen=null;saved=false;onChange({busy,saved,frozen});return true}
 return {submit,fresh};
}
if(typeof addEventListener!=='undefined')addEventListener('DOMContentLoaded',()=>{
 const panel=document.createElement('section');
 panel.style.cssText='border:1px solid #4e756e;padding:16px;margin:16px;border-radius:12px';
 panel.innerHTML='<h2>Локальная проверка · синтетика</h2><p>Выбери тестовую пару, сгенерируй события М1 и сохрани карточку. Реальных заявок и котировок нет.</p><button id="testA">STRKUSDT</button> <button id="testB">SOLUSDT</button> <button id="testTick">Тестовый тик</button><form id="testCard"><label>Действие <select name="action"><option value="pass">Пропуск</option><option value="idea">Идея</option><option value="unknown">Не знаю</option></select></label> <label>Стиль <select name="style"><option>scalp</option><option>intraday</option></select></label> <label>Причина <input name="reason" required></label> <button type="submit" id="testSave">Сохранить</button> <button type="button" id="testFresh">Новая карточка</button></form><pre id="testResult" aria-live="polite"></pre><h3>Ожидают подтверждения</h3><div id="testPending"></div><h3>Сохранённые решения</h3><pre id="testHistory"></pre>';
 document.body.prepend(panel);
 const get=id=>document.getElementById(id),form=get('testCard'),save=get('testSave'),fresh=get('testFresh');
 let sym=null,bar=null,up=false,replaying=false;
 const outbox=createOutbox({get length(){return localStorage.length},key:i=>localStorage.key(i),getItem:k=>localStorage.getItem(k),setItem:(k,v)=>localStorage.setItem(k,v),removeItem:k=>localStorage.removeItem(k)});
 const history=async()=>{try{const r=await fetch('/api/bridge/history');if(!r.ok)throw Error('HTTP '+r.status);const rows=await r.json();get('testHistory').textContent=rows.map(x=>[x.binding.symbol,x.fields?.action,x.fields?.reason,x.coverage,x.id].join(' · ')).join('\n')}catch(e){get('testHistory').textContent=e.message}};
 function pending(){
   const box=get('testPending');box.replaceChildren();
   try{
     const items=outbox.list();
     if(!items.length)box.textContent='Нет ожидающих записей';
     for(const item of items){
       const b=document.createElement('button');b.type='button';b.textContent='Повторить '+item.symbol+' · '+item.fields?.action+' · '+item.id.slice(0,8);b.disabled=replaying;
       b.onclick=async()=>{if(replaying)return;replaying=true;pending();try{await outbox.replay(item.raw,observer.submit);await history()}catch(e){get('testResult').textContent=e.message}finally{replaying=false;pending()}};
       box.append(b);
     }
   }catch(e){box.textContent='Локальные записи недоступны: '+e.message}
 }
 const c=cardController(observer,()=>focusM1.binding(),s=>{
   save.disabled=s.busy||s.saved;fresh.disabled=s.busy||!!s.frozen&&!s.saved;for(const id of ['testA','testB'])get(id).disabled=s.busy||!!s.frozen;
   for(const e of [form.elements.action,form.elements.style,form.elements.reason])e.disabled=!!s.frozen;
   save.textContent=s.frozen&&!s.saved?'Повторить ту же запись':'Сохранить';
   get('testResult').textContent=s.error?'Запись не подтверждена: '+s.error:s.result?JSON.stringify(s.result,null,2):s.busy?'Сохраняю…':'';
   if(s.saved)history();pending();
 },outbox);
 function pick(s){
   const t=Date.now();bar=Math.floor(t/60000)*60000;up=false;sym=s;
   const row={T:bar,c:Array(42).fill(100).concat(Array(8).fill(99))};
   snap={T:bar,now:t,local:t,res:[['STRKUSDT',row],['SOLUSDT',row]]};running=true;
   focusM1.select(s);fixtureSocket?.onopen?.();
 }
 get('testA').onclick=()=>pick('STRKUSDT');get('testB').onclick=()=>pick('SOLUSDT');
 get('testTick').onclick=()=>{if(!sym||!fixtureSocket)return;up=!up;fixtureSocket.onmessage?.({data:JSON.stringify({e:'kline',E:Date.now(),s:sym,k:{t:bar,T:bar+59999,i:'1m',s:sym,x:false,c:up?'112':'98'}})})};
 form.onsubmit=e=>{e.preventDefault();c.submit({action:form.elements.action.value,style:form.elements.style.value,reason:form.elements.reason.value})};
 fresh.onclick=()=>{if(c.fresh())form.reset()};
 history();pending();addEventListener('storage',pending);
});

if(typeof module!=='undefined')module.exports={cardController};
