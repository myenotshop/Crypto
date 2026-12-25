'use strict';
// This script is served ONLY by integration_app. All market input is synthetic.
let fixtureSocket;
if(typeof window!=='undefined')globalThis.WebSocket=class{constructor(){fixtureSocket=this}send(){}close(){}};
const observer=typeof window==='undefined'?null:createBridge(createTransport((...a)=>fetch(...a)),()=>({origin:performance.timeOrigin,mono:performance.now()}),()=>crypto.randomUUID());
// Standalone card lifecycle: retry the exact frozen click; explicit new card clears it.
function cardController(bridge,readBinding,onChange,outbox=null,lookup=null){
 let source=null,frozen=null,busy=false,saved=false,rejected=false;
 async function submit(fields){
   if(busy||saved||rejected)return;
   const retry=!!frozen;
   busy=true;onChange({busy,saved,frozen});
   try{
     if(source?.stale)throw Error('Отказ уже обработан в другой вкладке. Для отдельной записи выбери «Новая карточка».');
     if(!frozen)frozen=bridge.prepare(readBinding(),fields,source?.slot);
     onChange({busy,saved,frozen});
     let result;
     try{
       result=await (outbox?outbox.replay(frozen,bridge.submit,source):bridge.submit(frozen));
     }catch(e){
       // A different tab may already have verified the receipt and removed the slot.
       if(!retry||!e.notSent||!lookup)throw e;
       result=await lookup(frozen);
     }
     saved=true;source=null;onChange({busy:false,saved,frozen,result});
     return result;
   }catch(e){
     rejected=e.canCorrect===true;
     if(e.notSent&&!retry)frozen=null;
     onChange({busy:false,saved,frozen,rejected,notSent:!frozen,error:e.message});
   }
   finally{busy=false}
 }
 function fresh(item=null){if(busy||frozen&&!saved)return false;source=item;frozen=null;saved=false;onChange({busy,saved,frozen});return true}
 function correct(){
   if(busy||!frozen||!rejected||!outbox)return false;
   source=outbox.list().find(item=>item.raw===frozen&&item.rejection)||{stale:true};
   frozen=null;rejected=false;saved=false;
   onChange({busy,saved,frozen,notSent:true,error:source.stale?'Отказ уже обработан в другой вкладке. Текст оставлен в форме, проверь историю.':null});
   return true;
 }
 async function replay(item){
   if(item.raw===frozen)return submit();
   return outbox.replay(item.raw,bridge.submit,item);
 }
 return {submit,fresh,correct,replay};
}
function attemptText({summary:s,attempts}){
 const action={idea:'идея',pass:'пропуск',unknown:'не знаю'};
 const reasons={card:'поля карточки',binding:'пара или поток',selection:'выбор пары',
   receipts:'квитанции',transport:'доставка',window:'окно M1',request:'формат запроса',correction:'исправление'};
 const lines=[s.complete?'Проверенный снимок':'Неполный снимок. Есть повреждения или пробелы в истории.',
   'Уникальных записей '+s.unique_attempts+' · сохранено '+s.saved+' · отказов '+
   (s.rejection_history_known?s.rejected:'неизвестно (видно '+s.rejected+')')+
   ' · подтверждённых пропусков '+s.saved_passes+' · исправлений '+s.linked_corrections,
   'Порядок по идентификатору. Повторы доставки отдельно не считаются.'];
 for(const x of attempts){
   const status=x.status==='id_conflict'?'Конфликт ID':x.status==='rejected'?'Отказ':'Сохранено';
   const detail=x.issue?'данные не подтверждены':x.status==='rejected'?
     (reasons[x.rejection_category]||'причина неизвестна'):(action[x.action]||'действие неизвестно');
   const symbol=x.symbol?(x.symbol_state==='recorded'?x.symbol+' (без подтверждения выбора)':x.symbol):'пара не подтверждена';
   const link=x.correction_of_ref?' · исправление отказа '+x.correction_of_ref:'';
   lines.push([x.ref,status,symbol,detail].join(' · ')+link);
 }
 return lines.join('\n');
}
if(typeof addEventListener!=='undefined')addEventListener('DOMContentLoaded',()=>{
 const panel=document.createElement('section');
 panel.style.cssText='border:1px solid #4e756e;padding:16px;margin:16px;border-radius:12px';
 panel.innerHTML='<h2>Локальная проверка · синтетика</h2><p>Выбери тестовую пару, сгенерируй события М1 и сохрани карточку. Реальных заявок и котировок нет.</p><button id="testA">STRKUSDT</button> <button id="testB">SOLUSDT</button> <button id="testTick">Тестовый тик</button><form id="testCard"><label>Действие <select name="action"><option value="pass">Пропуск</option><option value="idea">Идея</option><option value="unknown">Не знаю</option></select></label> <label>Стиль <select name="style"><option>scalp</option><option>intraday</option></select></label> <label>Причина <input name="reason" maxlength="1000" required></label> <fieldset id="testPlan" hidden><legend>План идеи · только журнал</legend><label>Сторона <select name="side"><option value="">—</option><option value="long">Long</option><option value="short">Short</option></select></label> <label>Условие входа <input name="trigger" maxlength="500"></label> <label>Отмена <input name="cancel" maxlength="500"></label> <label>Цель <input name="target" maxlength="500"></label> <label>Срок, мин <input name="minutes" type="number" min="1" max="1440" step="1" value="15"></label></fieldset><label>Что нужно проверить <input name="needs" maxlength="1000"></label> <span id="testPair" aria-live="polite">Пара не выбрана</span> <button type="submit" id="testSave">Сохранить</button> <button type="button" id="testFresh">Новая карточка</button> <button type="button" id="testCorrect" hidden>Исправить отклонённую</button></form><pre id="testResult" aria-live="polite"></pre><h3>Ожидают подтверждения</h3><div id="testPending"></div><h3>Сохранённые решения</h3><pre id="testHistory"></pre>';
 panel.innerHTML+='<h3>Журнал попыток · синтетика</h3><button type="button" id="testAttemptsLoad">Обновить снимок</button><pre aria-live="polite" id="testAttempts" style="white-space:pre-wrap;overflow-wrap:anywhere;max-height:24rem;overflow:auto">Снимок ещё не запрошен</pre>';
 document.body.prepend(panel);
 const get=id=>document.getElementById(id),form=get('testCard'),save=get('testSave'),fresh=get('testFresh'),correct=get('testCorrect');
 const loadAttempts=get('testAttemptsLoad'),report=get('testAttempts');
 loadAttempts.onclick=async()=>{
   if(loadAttempts.disabled)return;
   loadAttempts.disabled=true;report.textContent='Проверяю записи…';
   try{
     const r=await fetch('/api/bridge/attempts',{signal:AbortSignal.timeout(10000)});
     if(!r.ok)throw Error();
     report.textContent=attemptText(await r.json());
   }catch{report.textContent='Снимок недоступен. Обнови его повторно.'}
   finally{loadAttempts.disabled=false}
 };
 // Only the actual focused chart and the local card are interactive in this fixture.
 for(const el of document.querySelectorAll('main > *'))if(el.id!=='focusBox'){el.hidden=true;el.style.display='none';el.inert=true}
 const plan=get('testPlan'),syncPlan=()=>{plan.hidden=form.elements.action.value!=='idea';for(const name of ['side','trigger','cancel','target','minutes'])form.elements[name].required=!plan.hidden};
 form.elements.action.onchange=syncPlan;syncPlan();
 let dirty=false;
 form.addEventListener('input',()=>{dirty=true});
 const mayReplace=()=>!dirty||confirm('Заменить текущий черновик? Несохранённые изменения будут потеряны.');
 let sym=null,bar=null,up=false,replaying=false;
 const outbox=createOutbox({get length(){return localStorage.length},key:i=>localStorage.key(i),getItem:k=>localStorage.getItem(k),setItem:(k,v)=>localStorage.setItem(k,v),removeItem:k=>localStorage.removeItem(k)});
 const history=async()=>{try{const r=await fetch('/api/bridge/history?with_count=1');if(!r.ok)throw Error('HTTP '+r.status);const {rows,total}=await r.json();get('testHistory').textContent='Показано '+rows.length+' из '+total+'\n'+rows.map(x=>[x.binding.symbol,x.fields?.action,x.fields?.style,x.fields?.reason,x.coverage,x.id].join(' · ')).join('\n')}catch(e){get('testHistory').textContent=e.message}};
 function pending(){
   const box=get('testPending');box.replaceChildren();
   try{
     const items=outbox.list();
     if(!items.length)box.textContent='Нет ожидающих записей';
     for(const item of items){
       const b=document.createElement('button');b.type='button';b.textContent=(item.rejection?'Отклонено · исправить ':'Повторить ')+item.symbol+' · '+item.fields?.action+' · '+item.id.slice(0,8);b.disabled=replaying;
       b.onclick=async()=>{
         if(replaying)return;
         if(item.rejection){
           if(!mayReplace())return;
           if(!c.fresh(item)){get('testResult').textContent='Заверши текущую карточку';return}
           restore(item.fields);dirty=true;pick(item.symbol);return;
         }
         replaying=true;pending();
         try{await c.replay(item);await history()}
         catch(e){get('testResult').textContent=e.message}
         finally{replaying=false;pending()}
       };
       box.append(b);
     }
   }catch(e){box.textContent='Локальные записи недоступны: '+e.message}
 }
 const readBinding=()=>{const b=focusM1.decisionBinding();return b&&b.symbol===sym?b:null};
 const c=cardController(observer,readBinding,s=>{
   save.disabled=s.busy||s.saved||!!s.rejected;correct.hidden=!s.rejected;fresh.disabled=s.busy||!!s.frozen&&!s.saved;for(const id of ['testA','testB'])get(id).disabled=s.busy||!!s.frozen;
   for(const name of ['action','style','reason','side','trigger','cancel','target','minutes','needs'])form.elements[name].disabled=!!s.frozen;
   save.textContent=s.frozen&&!s.saved?'Повторить ту же запись':'Сохранить';
   get('testResult').textContent=s.error?(s.notSent?'Не отправлено: ':s.rejected?'Окончательно отклонено: ':'Запись не подтверждена, возможно уже сохранена: ')+s.error:s.result?JSON.stringify(s.result,null,2):s.busy?'Сохраняю…':'';
   if(s.saved){dirty=false;history()}pending();
 },outbox,async raw=>{
   const id=JSON.parse(raw).requestId;
   const r=await fetch('/api/bridge/receipt/'+encodeURIComponent(id),{signal:AbortSignal.timeout(1800)});
   if(!r.ok)throw Error('Нет подтверждённой квитанции. Проверь историю и очередь.');
   return verifyReceipt(raw,await r.json());
 });
 function pick(s){
   const t=Date.now();bar=Math.floor(t/60000)*60000;up=false;sym=s;
   const row={T:bar,c:Array(42).fill(100).concat(Array(8).fill(99))};
   snap={T:bar,now:t,local:t,res:[['STRKUSDT',row],['SOLUSDT',row]]};running=true;
   focusM1.select(s);fixtureSocket?.onopen?.();get('testPair').textContent=readBinding()?'Карточка: '+s:'Выбор '+s+' не подтверждён локально; черновик не отправляется';
 }
 get('testA').onclick=()=>pick('STRKUSDT');get('testB').onclick=()=>pick('SOLUSDT');
 get('testTick').onclick=()=>{if(!sym||!fixtureSocket)return;up=!up;fixtureSocket.onmessage?.({data:JSON.stringify({e:'kline',E:Date.now(),s:sym,k:{t:bar,T:bar+59999,i:'1m',s:sym,x:false,c:up?'112':'98'}})})};
 function restore(fields){
   for(const n of ['action','style','reason','needs'])form.elements[n].value=fields?.[n]??(n==='action'?'pass':n==='style'?'scalp':'');
   for(const n of ['side','trigger','cancel','target','minutes'])form.elements[n].value=fields?.plan?.[n]??(n==='minutes'?'15':'');
   syncPlan();
 }
 form.onsubmit=e=>{e.preventDefault();const b=readBinding();if(b)get('testPair').textContent='Карточка: '+b.symbol+(b.streamStopped?' · поток остановлен':'');const v=n=>form.elements[n].value,action=v('action');
   c.submit({schema:1,action,style:v('style'),reason:v('reason'),needs:v('needs'),plan:action==='idea'?{side:v('side'),trigger:v('trigger'),cancel:v('cancel'),target:v('target'),minutes:v('minutes')}:null});
 };
 correct.onclick=()=>{try{if(c.correct())dirty=true}catch(e){get('testResult').textContent=e.message}};
 fresh.onclick=()=>{if(mayReplace()&&c.fresh()){form.reset();dirty=false;syncPlan()}};
 history();pending();addEventListener('storage',pending);
});

if(typeof module!=='undefined')module.exports={cardController};
