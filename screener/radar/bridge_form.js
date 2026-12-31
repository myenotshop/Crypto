'use strict';
// This script is served ONLY by integration_app. All market input is synthetic.
let fixtureSocket;
function fixtureFeed(){return fixtureSocket={send(){},close(){}}}
const observer=typeof window==='undefined'||typeof createBridge!=='function'||typeof createTransport!=='function'?
 null:createBridge(createTransport((...a)=>fetch(...a)),()=>({origin:performance.timeOrigin,mono:performance.now()}),()=>crypto.randomUUID());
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
   'Получен в '+new Date().toLocaleTimeString('ru-RU')+'. Обновляется вручную.',
   'Уникальных записей '+s.unique_attempts+' · сохранено '+s.saved+' · отказов '+
   (s.rejection_history_known?s.rejected:'неизвестно (видно '+s.rejected+')')+
   ' · подтверждённых пропусков '+s.saved_passes+' · исправлений '+s.linked_corrections,
   'Порядок по идентификатору. Повторы доставки отдельно не считаются.'];
 if(s.unknown_reasons)lines.push('Отказов с неизвестной причиной — '+s.unknown_reasons);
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
// V2 synthetic closes in 1/100000 units. Only the prefix available at this step is emitted.
function fixtureSeries(side,n,T){
 const bars=Array.from({length:95},(_,i)=>{
   const j=n-94+i,at=T-(94-i)*60000;
   const ramp=Math.max(0,15+j);
   const ticks=side===0?10000000:j<=0?
     (side===1?9810000+14000*ramp:8710-12*ramp):
     (side===1?[10028000,10037000,10114000,10155000,10193000]:[8523,8516,8597,8586,8575])[j-1];
   if(!Number.isSafeInteger(ticks)||ticks<=0)throw Error('missing synthetic close');
   // Only close and quote turnover are modelled. No invented OHLC or base volume.
   return [at-60000,null,null,null,(ticks/100000).toFixed(side===-1?5:2),null,at-1,'30000'];
 });
 return {bars,data:Radar.series(bars,T)};
}
// Each next scan is computed only from
// the committed response of the previous scan and the current synthetic bars.
function paperFrame(snapshot,side){
 const M=60000,start=1800000000000;
 const {state,journal,active}=snapshot;
 const paired=snapshot.comparisons.some(c=>c.ref===active);
 const n=state.last===0?0:state.last===start?2:state.last===start+2*M?(paired?3:5):state.last===start+3*M?5:null;
 if(n===null)return null;
 const T=start+n*M,now=T+2000;
 const label=side===1?'fixture-long-':'fixture-short-';
 const v2=journal===label+'v2';
 if(![1,-1].includes(side)||!v2&&journal!==label+'v1')throw Error('wrong fixture');
 // Existing packets must be resumed with the exact v1 generator.
 const legacySeries=(direction,tail)=>{
   const bars=Array.from({length:95},(_,i)=>{
     const at=T-(94-i)*M,j=n-94+i;
     const value=j<=0?(100+direction*.14*Math.max(0,15+j)).toFixed(2):(tail[j]||'100');
     return [at-M,'0','0','0',value,'0',at-1,'30000'];
   });
   return {bars,data:Radar.series(bars,T)};
 };
 const market=v2?fixtureSeries(side,n,T):legacySeries(side,side===1?{2:'100.37',3:'101.14',5:'101.93'}:{2:'0.08516',3:'0.08597',5:'0.08575'});
 const res=[['SOLUSDT',(v2?fixtureSeries(0,n,T):legacySeries(0,{})).data],['STRKUSDT',market.data]];
 // The final scan has no eligible quote for a new plan, so Paper records a skip.
 const books=new Map(n===5?[]:res.map(([s,a])=>{
   const mid=v2?Math.round(a.c.at(-1)*100000):10000000,half=mid<100000?1:1000;
   return [s,{bidPrice:(mid-half)/100000,askPrice:(mid+half)/100000,time:now-2}];
 }));
 const next=Paper.step(state,{T,now,res,books});
 const rows=next.log.slice(state.log.length-(active?1:0));
 const closes=[];
 if(active){
   // At exit read the +3 candle again from this scan, never from the saved comparison.
   for(const index of paired&&n===5?[-1,-3]:[-1]){
     const b=market.bars.at(index);
     closes.push({symbol:'STRKUSDT',open_time:b[0],close_time:b[6],close:b[4],received_at:now});
   }
 }
 return {journal,previous:state.last,last:T,recorded_at:now+1,plan_sha256:active,rows,closes,
         ...(v2?{window:res.map(([symbol,a])=>({symbol,T:a.T,c:a.c,v:a.v,quote:books.get(symbol)??null}))}:{}),
         ...(n===0?{comparison:'wait_one_m1_v1'}:{})};
}

// Compare a local JSON download with an independently audited receipt. The file
// cannot fill gaps in SQLite or prove what the user saw. No data leaves the page.
function matchFixtureEvents(doc,row){
 const need=(ok,why)=>{if(!ok)throw Error(why)};
 const b=row?.binding,events=doc?.events,integer=Number.isSafeInteger;
 need(b?.mode==='fixture'&&b.source==='binance-usdm-focus-m1'&&typeof b.tab==='string'&&
      integer(b.stream)&&b.stream>0&&integer(b.through)&&b.through>=0&&integer(row.through)&&
      row.through>b.through&&Number.isFinite(row.browser_decision)&&
      row.coverage==='observed_only'&&row.flags?.length===0&&row.missing?.length===0&&
      !row.untracked&&Array.isArray(row.evidence)&&row.evidence.length===row.through-b.through,
      'Для карточки нет полного набора квитанций до клика.');
 need(doc?.v===2&&doc.source===b.source&&doc.mode==='fixture'&&doc.synthetic===true&&
      doc.training_eligible===false&&doc.tab===b.tab,'Проверь режим и вкладку выгрузки.');
 need(integer(doc.through)&&doc.through>=row.through&&Array.isArray(events)&&
      events.length===Math.min(doc.through,500),'Файл старее карточки или в нём пропущены события.');
 const dropped=doc.through-events.length;
 // Older v2 files lack both fields. Derive the boundary from their sequence.
 if(Object.hasOwn(doc,'firstSeq')||Object.hasOwn(doc,'evicted')){
   need(doc.firstSeq===dropped+1&&doc.evicted===dropped,'Неверная граница выгрузки.');
 }
 need(dropped<=b.through,'Начало выбора уже вытеснено из файла. Нужна более ранняя выгрузка.');
 const equal=(a,b)=>a===b||!!a&&!!b&&typeof a==='object'&&typeof b==='object'&&
   Array.isArray(a)===Array.isArray(b)&&Object.keys(a).length===Object.keys(b).length&&
   Object.keys(a).every(k=>Object.hasOwn(b,k)&&equal(a[k],b[k]));
 const origin=row.evidence[0].event.tick.origin,chosen=[];
 let stream=0,symbol,last=-1;
 for(const [i,e] of events.entries()){
   const tick=e?.tick;
   need(e?.seq===dropped+i+1&&e.tab===b.tab&&e.source===b.source&&e.mode===b.mode&&
        e.interval==='1m'&&integer(e.stream)&&e.stream>=stream&&e.stream>0&&
        (stream!==e.stream||symbol===e.symbol)&&typeof e.symbol==='string'&&
        (e.stream!==b.stream||e.symbol===b.symbol)&&
        (e.seq<=b.through?e.stream<b.stream:e.stream>=b.stream)&&
        Number.isFinite(origin)&&tick?.origin===origin&&Number.isFinite(tick.received)&&
        tick.received>=0&&tick.received>=last,'Нарушен порядок событий, часов или пар.');
   last=tick.received;stream=e.stream;symbol=e.symbol;
   if(e.seq<=b.through)continue;
   if(e.seq>row.through){
     need(last>=row.browser_decision,'После границы есть событие с более ранним временем.');
     continue;
   }
   const proof=row.evidence[chosen.length];
   const {domMs,frame,frameMs,...observed}=tick;
   need(e.stream===b.stream&&last<row.browser_decision&&proof.seq===e.seq&&
        proof.browser_received===last&&equal({...e,tick:observed},proof.event),
        'Событие до клика расходится с локальной записью.');
   // Frame timing is unverified client metadata. Exclude it from the evidence.
   const timed=Number.isFinite(frame)&&Number.isFinite(frameMs)&&Number.isFinite(domMs)&&
     domMs>=0&&domMs<=frameMs&&frame>=last&&Math.abs(frame-last-frameMs)<1e-6;
   chosen.push({seq:e.seq,status:proof.event.status,
     frame:!timed?'unknown':frame<row.browser_decision?'before':'not_before'});
 }
 need(chosen.length===row.evidence.length,'Не хватает событий карточки.');
 return {events:chosen,evicted:dropped,synthetic:true,training_eligible:false};
}

function setupFixtureCheck(get){
 const select=get('fixtureChoice'),input=get('fixtureFile'),button=get('fixtureCompare'),out=get('fixtureMatch');
 const detail=get('fixtureSelected'),timeline=get('fixtureTimeline'),steps=get('fixtureSteps');
 function clearSteps(){timeline.hidden=true;timeline.open=false;steps.textContent=''}
 function showSteps(row,events){
   const names=new Map([['early','Предварительное пересечение'],['cancelled','Отмена'],
     ['partial','Неполная минута'],['unknown','Разрыв'],['confirmed','Подтверждение на закрытии'],
     ['closeOnly','Пересечение только на закрытии']]);
   const frames={before:'кадр до клика',not_before:'кадр не раньше клика',unknown:'кадр неизвестен'};
   // Keep the timeline inside the matched decision, even if the file goes further.
   steps.textContent=events.map((x,i)=>{
     const proof=row.evidence[i],lead=row.browser_decision-proof.browser_received;
     const ms=lead<0.1?'<0,1':lead.toFixed(1).replace('.',',');
     const arrow=proof.event.dir===1?' ↑':proof.event.dir===-1?' ↓':'';
     return '№ '+x.seq+' · '+(names.get(x.status)||'Неизвестное событие')+arrow+
       ' · получено за '+ms+' мс до клика · '+frames[x.frame];
   }).join('\n');
   timeline.hidden=false;
 }
 let records=new Map(),active=null;
 const plain=s=>String(s??'').replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g,' ').trim();
 const reason=x=>plain(x.fields?.reason)||'Без причины';
 const action=x=>({pass:'Пропуск',idea:'Идея',unknown:'Не знаю'})[x.fields?.action]||'Решение';
 function stamp(x){
   // Only the browser clock shares the event origin. Server ticks are monotonic.
   const origin=x.evidence?.[0]?.event?.tick?.origin,mono=x.browser_decision;
   if(!Number.isFinite(mono))return 'время неизвестно';
   if(!Number.isFinite(origin)||!Number.isFinite(new Date(origin+mono).getTime()))
     return '+'+Math.round(mono)+' мс во вкладке';
   return new Date(origin+mono).toLocaleString('ru-RU',{timeZone:'Europe/Kyiv',hour12:false})+' Киев';
 }
 function describe(){
   const x=records.get(select.value);
   detail.textContent=x?[x.binding.symbol,action(x),stamp(x),'до № '+x.through,reason(x),x.id].join(' · '):'';
 }
 function reset(message=''){
   const old=active;active=null;old?.abort();
   clearSteps();button.disabled=false;out.textContent=message;
   describe();
 }
 select.onchange=input.onchange=()=>reset(active?'Выбор изменён. Запусти сверку заново.':'');
 addEventListener('pageshow',e=>{
   if(e.persisted){select.value='';input.value='';reset()}
 });
 button.onclick=async()=>{
   if(active)return;
   clearSteps();
   const id=select.value,file=input.files?.[0],selected=records.get(id);
   if(!selected||!/^[A-Za-z0-9_-]{1,80}$/.test(id)||!file||file.size>1024*1024){
     out.textContent='Выбери карточку и файл учебных событий JSON до 1 МБ.';return;
   }
   const job=active=new AbortController();
   const current=()=>active===job&&id===select.value&&file===input.files?.[0];
   button.disabled=true;out.textContent='Сверяю события…';
   try{
     const raw=await file.text();
     if(!current())return;
     const doc=JSON.parse(raw);
     const signal=AbortSignal.any([job.signal,AbortSignal.timeout(5000)]);
     const r=await fetch('/api/bridge/receipt/'+id,{signal});
     if(!current())return;
     if(!r.ok)throw Error();
     const row=await r.json();
     if(!current())return;
     // Both endpoints serve the same canonical SQLite result. Do not silently
     // compare a different snapshot, even when the ID happens to be reused.
     if(row.id!==id||JSON.stringify(row)!==JSON.stringify(selected)){
       out.textContent='Квитанция отличается от выбранной записи. Обнови историю и проверь выбор.';return;
     }
     let match;
     try{match=matchFixtureEvents(doc,row)}
     catch(e){out.textContent='Совпадение не подтверждено. '+e.message;return}
     const a=match.events,count=k=>a.filter(x=>x.frame===k).length;
     out.textContent=[
       row.binding.symbol+' · '+id+' · синтетика',
       'Прочитан файл «'+(plain(file.name)||'JSON')+'». Сверено содержимое на момент чтения.',
       'С журналом совпало событий до клика — '+a.length+' (№ '+a[0].seq+'–'+a.at(-1).seq+').',
       'Оценка по файлу. Кадр страницы до клика — '+count('before')+', в момент клика или позже — '+count('not_before')+', неизвестно — '+count('unknown')+'.',
       'График мог быть за пределами экрана. Доставка не доказывает просмотр или полноту минуты.',
       a.some(x=>x.status==='partial'||x.status==='unknown')?'В выбранном отрезке есть неполная минута или разрыв.':'',
       match.evicted?'Из начала вкладки вытеснено событий — '+match.evicted+'. Выбранное окно сохранено.':'',
       'Обучение отключено.'
     ].filter(Boolean).join('\n');
     showSteps(row,a);
   }catch{if(current())out.textContent='Не удалось прочитать файл или проверенную квитанцию.'}
   finally{if(active===job){active=null;button.disabled=false}}
 };
 return rows=>{
   const old=select.value,previous=records.get(old);
   records=new Map(rows.map(x=>[x.id,x]));
   const keep=previous&&JSON.stringify(previous)===JSON.stringify(records.get(old));
   select.replaceChildren();
   const add=(id,label)=>{const option=document.createElement('option');option.value=id;option.textContent=label;select.append(option)};
   add('','Выбери решение');
   for(const x of rows){
     const summary=Array.from(reason(x));
     add(x.id,[x.binding.symbol,action(x),summary.slice(0,24).join('')+(summary.length>24?'…':''),
       stamp(x),x.id.slice(0,8)].join(' · '));
   }
   select.value=keep?old:'';
   if(keep)describe();
   else reset(old?'Выбранная запись изменилась или отсутствует в списке. Выбери решение заново.':'');
 };
}

function setupPaper(get){
 const output=get('fixturePaperReport'),buttons=['fixtureLong','fixtureShort','readLong','readShort',
   'legacyLong','legacyShort','resumeLong','resumeShort'].map(get);
 // A storage event can arrive after a user click. Keep what this tab actually
 // showed for each journal, even while a different version is on screen.
 const displayed=new Map();
 let busy=false,visible=null;
 function changed(event){
   if(!visible||busy||event.key!==null&&event.key!==visible.key)return;
   try{if(localStorage.getItem(visible.key)===visible.tip)return}catch{}
   output.textContent=visible.label+' · Данные изменились в другой вкладке. '+visible.hint;
   visible=null;
 }
 async function show(side,advance,version=2){
   if(busy)return;
   busy=true;visible=null;for(const b of buttons)b.disabled=true;
   const direction=side===1?'лонг':'шорт',label=(version===1?'Архив v1':'Синтетика v2')+' · '+direction;
   const hint=version===1?'Раскрой «Архив v1» и нажми «Открыть '+direction+' v1».':
     'Нажми «Открыть сохранённый '+direction+' v2».';
   const prefix=side===1?'fixture-long-v':'fixture-short-v',journal=prefix+version;
   const keyFor=name=>'enot.fixture.checkpoint.'+name;
   const key=keyFor(journal),pending='enot.fixture.recover.'+journal;
   output.textContent=label+' · Сверяю сохранённый план…';
   try{
     const call=async(name,packet=null)=>{
       const witness=localStorage.getItem(keyFor(name)),headers={};
       if(witness!==null)headers['X-Fixture-Checkpoint']=witness;
       const opts={headers,signal:AbortSignal.timeout(7000)};
       if(packet){
         headers['Content-Type']='application/json';
         opts.method='POST';opts.body=JSON.stringify(packet);
       }
       const r=await fetch('/api/bridge/paper'+(packet?'':'/'+name),opts);
       if(r.status===503)throw Error('busy');
       if(r.status===409)throw Error('conflict');
       if(!r.ok)throw Error();
       const x=await r.json();
       if(x.mode!=='fixture_paper'||x.training_eligible!==false||x.journal!==name||
          !/^\d+:[0-9a-f]{64}$/.test(x.checkpoint))throw Error();
       return x;
     };
     // Capture the cursor at click time. Two pages clicking from the same
     // checkpoint must not consume two consecutive minutes.
     const clicked=localStorage.getItem(key);
     let notice='';
     const stored=await navigator.locks.request(key,async()=>{
       const seen=localStorage.getItem(key);
       let current=await call(journal);
       const recovering=localStorage.getItem(pending)!==null;
       if(recovering)notice='После сбоя журнал перечитан без дополнительного перехода.';
       else if(clicked!==seen||seen!==null&&current.checkpoint!==seen||
               displayed.has(key)&&displayed.get(key)!==current.checkpoint)
         notice='Журнал обновлён. Показан последний сохранённый шаг без перехода.';
       const packet=advance&&!notice&&(version===2||current.active)&&paperFrame(current,side);
       if(packet){
         localStorage.setItem(key,current.checkpoint);
         localStorage.setItem(pending,current.checkpoint);
         if(localStorage.getItem(pending)!==current.checkpoint||localStorage.getItem(key)!==current.checkpoint)throw Error();
         try{current=await call(journal,packet)}
         catch(e){
           // A rejected packet was not committed. Unknown transport outcomes
           // must be settled by reading this exact version before advancing.
           if(e.message==='conflict')localStorage.removeItem(pending);
           throw e;
         }
       }
       localStorage.setItem(key,current.checkpoint);
       if(localStorage.getItem(key)!==current.checkpoint)throw Error();
       if(recovering||packet)localStorage.removeItem(pending);
       return current;
     });
     displayed.set(key,stored.checkpoint);
     visible={key,tip:stored.checkpoint,label,hint};
     if(!stored.state.log.length){
       let archive='';
       if(version===2){
         try{
           const old=await call(prefix+1);
           if(old.state.log.length)archive=' Есть отдельная запись в архиве v1. Нажми «Открыть '+direction+' v1».';
         }catch{archive=' Архив v1 проверить не удалось.'}
       }
       output.textContent=label+' · сохранённых шагов нет.'+archive+(notice?' '+notice:'');
       return;
     }
     const x=stored.state.log[0],proof=stored.report.items.find(i=>i.verdict==='confirmed');
     const title=x.symbol+' · '+(x.side===1?'лонг':'шорт')+' · вход +2 мин · выход +5 мин';
     const lines=[title,version===1?'Архив v1 · целостность ряда неизвестна. В шорте менялся масштаб цены.':
       'Синтетика v2 · закрытия, обороты и котировки сверены с образцом.'];
     if(notice)lines.unshift(notice);
     if(stored.legacy_frames)lines.push('До начала контроля сохранено срезов — '+stored.legacy_frames+
       '. Их исходная целостность неизвестна.');
     const pair=stored.comparisons.find(c=>c.ref===(proof?.ref??stored.active));
     if(pair)lines.push('Сравнение по тому же плану — вход через 3 минуты, общий выход через 5 минут.');
     if(x.status==='planned')lines.push('План сохранён до входа. Следующий шаг — виртуальный вход.');
     else if(x.status==='entered')lines.push('Виртуальный вход по '+x.entry+'. '+(
       pair&&stored.state.last===x.entryAt?'Следующий шаг — цена через минуту.':
       pair?'Срез +3 мин сохранён. Следующий шаг — сверка выхода.':'Следующий шаг — сверка выхода.'));
     else if(proof&&x.status==='closed'){
       const fmt=v=>v.toFixed(5)+'%';
       const p=proof.pnl;
       lines.push('Вход '+x.entry+' · выход '+x.exit,
         'До расходов '+fmt(p.gross)+' · комиссии '+fmt(p.fees)+' · проскальзывание '+fmt(p.slip),
         'После расходов '+fmt(p.net)+' · расчёт проверен',
         'Новый план пропущен. Нет свежей котировки для следующего входа.');
       if(pair?.status==='paired'){
         const d=pair.delayed;
         lines.push('Вариант +3 мин по '+pair.entry+' · до расходов '+fmt(d.gross)+
           ' · комиссии '+fmt(d.fees)+' · проскальзывание '+fmt(d.slip),
           'После расходов '+fmt(d.net)+' · разница с +2 мин '+pair.delta_pp.toFixed(5)+' п.п.');
       }else if(pair){
         const reason=pair.status==='missing_timely_frame'?
           'Нет своевременной записи на минуте '+pair.missing_minutes.map(n=>'+'+n).join(', '):
           pair.status==='conflicting_wait_close'?'Цена +3 мин изменилась при повторном чтении':
           'Нет повторной сверки цены +3 мин';
         lines.push('Сравнение недоступно. '+reason+'.');
       }
     }else throw Error();
     output.textContent=lines.join('\n');
   }catch(e){
     visible=null;
     output.textContent=label+' · '+(e.message==='conflict'?'Срез или история не прошли проверку. ':
       e.message==='busy'?'Журнал занят. Повтори чтение позже. ':'Подтверждения нет. ')+hint;
   }
   finally{busy=false;for(const b of buttons)b.disabled=false;changed({key})}
 }
 buttons[0].onclick=()=>show(1,true);buttons[1].onclick=()=>show(-1,true);
 buttons[2].onclick=()=>show(1,false);buttons[3].onclick=()=>show(-1,false);
 buttons[4].onclick=()=>show(1,false,1);buttons[5].onclick=()=>show(-1,false,1);
 buttons[6].onclick=()=>show(1,true,1);buttons[7].onclick=()=>show(-1,true,1);
 return changed;
}

if(typeof addEventListener!=='undefined')addEventListener('DOMContentLoaded',()=>{
 if(!observer||typeof createOutbox!=='function'||typeof verifyReceipt!=='function'||
    typeof focusM1==='undefined'||!focusM1||typeof Paper==='undefined'||typeof Radar==='undefined')return;
 const root=document.getElementById('fixtureRoot');
 if(!root)return;
 const panel=document.createElement('section');
 panel.style.cssText='border:1px solid #4e756e;padding:16px;margin:16px;border-radius:12px';
 panel.innerHTML='<h2>Локальная проверка · синтетика</h2><p>Выбери тестовую пару, сгенерируй события М1 и сохрани карточку. Реальных заявок и котировок нет.</p><button id="testA">STRKUSDT</button> <button id="testB">SOLUSDT</button> <button id="testTick">Тестовый тик</button><form id="testCard"><label>Действие <select name="action"><option value="pass">Пропуск</option><option value="idea">Идея</option><option value="unknown">Не знаю</option></select></label> <label>Стиль <select name="style"><option>scalp</option><option>intraday</option></select></label> <label>Причина <input name="reason" maxlength="1000" required></label> <fieldset id="testPlan" hidden><legend>План идеи · только журнал</legend><label>Сторона <select name="side"><option value="">—</option><option value="long">Long</option><option value="short">Short</option></select></label> <label>Условие входа <input name="trigger" maxlength="500"></label> <label>Отмена <input name="cancel" maxlength="500"></label> <label>Цель <input name="target" maxlength="500"></label> <label>Срок, мин <input name="minutes" type="number" min="1" max="1440" step="1" value="15"></label></fieldset><label>Что нужно проверить <input name="needs" maxlength="1000"></label> <span id="testPair" aria-live="polite">Пара не выбрана</span> <button type="submit" id="testSave">Сохранить</button> <button type="button" id="testFresh">Новая карточка</button> <button type="button" id="testCorrect" hidden>Исправить отклонённую</button></form><pre id="testResult" aria-live="polite"></pre><h3>Ожидают подтверждения</h3><div id="testPending"></div><h3>Сохранённые решения</h3><pre id="testHistory"></pre>';
 panel.innerHTML+='<h3 id="fixtureCheck">События M1 до решения</h3>'+
   '<p>Выбери решение и файл из той же вкладки. Сверяются события до клика. Время самой выгрузки не проверяется. Файл читается локально.</p>'+
   '<label>Карточка из истории <select id="fixtureChoice"></select></label><div id="fixtureSelected" class="sub" aria-live="polite"></div>'+
   '<label>Учебные события <input id="fixtureFile" type="file" accept=".json,application/json"></label>'+
   '<button type="button" id="fixtureCompare">Сверить с журналом</button><pre role="status" id="fixtureMatch"></pre>'+
   '<details id="fixtureTimeline" hidden><summary>События до клика по порядку</summary><pre id="fixtureSteps"></pre></details>';
 panel.innerHTML+='<h3>Журнал попыток · синтетика</h3><button type="button" id="testAttemptsLoad">Обновить снимок</button><pre aria-live="polite" id="testAttempts" style="white-space:pre-wrap;overflow-wrap:anywhere;max-height:24rem;overflow:auto">Снимок ещё не запрошен</pre>';
 panel.innerHTML+='<h3>Бумажная проверка M1 · синтетика</h3><p>План, виртуальный вход и итог сохраняются отдельно от ручных карточек. Реальных сделок нет.</p>'+
   '<p><button type="button" id="readLong">Открыть сохранённый лонг v2</button> <button type="button" id="readShort">Открыть сохранённый шорт v2</button></p>'+
   '<button type="button" id="fixtureLong">Лонг v2 · следующий шаг</button> <button type="button" id="fixtureShort">Шорт v2 · следующий шаг</button>'+
   '<details><summary>Архив v1 · старый масштаб цен</summary><p>Только чтение и завершение ранее начатых примеров.</p>'+
   '<button type="button" id="legacyLong">Открыть лонг v1</button> <button type="button" id="legacyShort">Открыть шорт v1</button> '+
   '<button type="button" id="resumeLong">Продолжить лонг v1</button> <button type="button" id="resumeShort">Продолжить шорт v1</button></details>'+
   '<pre style="white-space:pre-wrap" aria-live="polite" id="fixturePaperReport"></pre>';
 root.prepend(panel);
 const get=id=>document.getElementById(id),form=get('testCard'),save=get('testSave'),fresh=get('testFresh'),correct=get('testCorrect');
 // Move the existing chart before the form without recreating its event handlers.
 form.before?.(get('focusBox'));
 const choices=setupFixtureCheck(get);
 const paperChanged=setupPaper(get);
 const loadAttempts=get('testAttemptsLoad'),report=get('testAttempts');
 let revision=0,requested=false;
 function invalidate(){
   revision++;
   if(requested)report.textContent='Снимок мог устареть. Обнови его после записи.';
 }
 loadAttempts.onclick=async()=>{
   if(loadAttempts.disabled)return;
   requested=true;
   const version=revision;
   loadAttempts.disabled=true;report.textContent='Проверяю записи…';
   try{
     const r=await fetch('/api/bridge/attempts',{signal:AbortSignal.timeout(10000)});
     if(!r.ok)throw Error();
     const data=await r.json();
     if(version===revision)report.textContent=attemptText(data);
   }catch{if(version===revision)report.textContent='Снимок недоступен. Обнови его повторно.'}
   finally{loadAttempts.disabled=false}
 };
 const plan=get('testPlan'),syncPlan=()=>{plan.hidden=form.elements.action.value!=='idea';for(const name of ['side','trigger','cancel','target','minutes'])form.elements[name].required=!plan.hidden};
 form.elements.action.onchange=syncPlan;syncPlan();
 let dirty=false;
 form.addEventListener('input',()=>{dirty=true});
 const mayReplace=()=>!dirty||confirm('Заменить текущий черновик? Несохранённые изменения будут потеряны.');
 let sym=null,bar=null,up=false,replaying=false;
 const outbox=createOutbox({get length(){return localStorage.length},key:i=>localStorage.key(i),getItem:k=>localStorage.getItem(k),setItem:(k,v)=>localStorage.setItem(k,v),removeItem:k=>localStorage.removeItem(k)});
 let historyVersion=0;
 async function history(){
   const version=++historyVersion;
   try{
     const r=await fetch('/api/bridge/history?with_count=1');
     if(!r.ok)throw Error('HTTP '+r.status);
     const {rows,total,skipped}=await r.json();
     if(version!==historyVersion)return;
     choices(rows);
     const warning=skipped?' · не прошли проверку среди последних 100 — '+skipped:'';
     get('testHistory').textContent='Показано '+rows.length+' из '+total+warning+'\n'+
       rows.map(x=>[x.binding.symbol,x.fields?.action,x.fields?.style,x.fields?.reason,x.coverage,x.id].join(' · ')).join('\n');
   }catch(e){if(version===historyVersion){choices([]);get('testHistory').textContent=e.message}}
 }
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
         replaying=true;invalidate();pending();
         try{await c.replay(item);await history()}
         catch(e){get('testResult').textContent=e.message}
         finally{replaying=false;invalidate();pending()}
       };
       box.append(b);
     }
   }catch(e){box.textContent='Локальные записи недоступны: '+e.message}
 }
 const readBinding=()=>{const b=focusM1.decisionBinding();return b&&b.symbol===sym?b:null};
 const c=cardController(observer,readBinding,s=>{
   if(s.busy||s.saved||s.error&&!s.notSent)invalidate();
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
   get('fixtureStatus').textContent='Локальные примеры. Связи с биржей нет.';
   focusM1.select(s);fixtureSocket?.onopen?.();get('testPair').textContent=readBinding()?'Карточка: '+s:'Выбор '+s+' не подтверждён локально; черновик не отправляется';
 }
 get('testA').onclick=()=>pick('STRKUSDT');get('testB').onclick=()=>pick('SOLUSDT');
 get('testTick').onclick=()=>{if(!sym||!fixtureSocket?.onmessage){
   get('testPair').textContent='Нет активного потока. Выбери тестовую пару заново.';
   get('fixtureStatus').textContent='Тик не добавлен. Выбери пару заново.';return;
 }up=!up;fixtureSocket.onmessage?.({data:JSON.stringify({e:'kline',E:Date.now(),s:sym,k:{t:bar,T:bar+59999,i:'1m',s:sym,x:false,c:up?'112':'98'}})})};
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
 history();pending();addEventListener('storage',e=>{
   paperChanged(e);
   if(e.key===null||e.key?.startsWith('enot.fixture.pending.v1.'))invalidate();
   pending();
 });
 document.getElementById('fixtureStatus').textContent='Локальные примеры. Связи с биржей нет.';
 root.inert=false;
 root.hidden=false;
});

if(typeof module!=='undefined')module.exports={cardController,matchFixtureEvents};
