'use strict';
// Browser-local snapshots, one atomic key per copy. No persisted timers or side effects on load.
const Watch=(()=>{
  const $=id=>document.getElementById('w'+id), M=60000, key=Workspace.prefs+':watch1';
  const fmt='enot-watch-1', stamp=Workspace.stamp, str=JSON.stringify;
  const tags={wait:'Ждём M5',return:'Ждём ретеста',confirmed:'Пробой подтверждён',touch:'Касание зоны',
    cancel:'План отменён',miss:'Движение упущено',expired:'Срок истёк',jump:'Зона пропущена',unclear:'Порядок неизвестен'};
  let list=[],auto=false,running=false,timer,warn='',memory=false,raw=null;
  const errors=new Map();
  const get=id=>list.find(r=>r.id===id);
  const end=r=>r.p.start+r.rows.length*M;
  const result=r=>PlanEngine.evaluate(r.p,r.rows,end(r));
  const active=r=>['wait','return'].includes(result(r).state);
  const news=r=>result(r).events.filter(e=>e.state!=='close');
  const due=e=>e.time+(['confirmed','expired'].includes(e.state)?0:M)+SETTLE_MS;
  const pending=r=>active(r)&&!r.alt&&!r.paused&&!r.blocked;
  const signal=()=>window.dispatchEvent(new Event('watch-sync'));
  const check=ok=>{if(!ok)throw Error('Неверная или повреждённая копия наблюдений.')};
  function series(a,t){
    check(Array.isArray(a));
    a.forEach((row,i)=>{
      check(Array.isArray(row)&&row.length===6&&row.every(Number.isFinite));
      const [time,o,h,l,c,v]=row;
      check(time===t+i*M&&l>0&&l<=Math.min(o,c)&&h>=Math.max(o,c)&&v>=0);
    });
  }
  function validate(arr){
    if(Array.isArray(arr)&&arr.length>150)throw Error('В этой копии 150 планов. Выгрузи JSON и открой HTML под новым именем.');
    check(Array.isArray(arr)&&new Set(arr.map(r=>r.id)).size===arr.length);
    for(const r of arr){
      check(typeof r.id==='string'&&/^[0-9a-f]{32}$/.test(r.id)&&Workspace.validSymbol(r.coin));
      const p=PlanEngine.validate(r.p);
      check(p.start>=1577836800000&&p.start<=4102444800000);
      if(r.source){
        Scenario.validate(r.source,p,r.coin);
        if(r.before){
          series(r.before,r.source.T);
          check(r.before.length===(p.start-r.source.T)/M);
          check(Boolean(r.blocked)===Scenario.guard(p,r.before));
          if(r.blocked)check(!r.rows.length);
        }else check(!r.blocked&&!r.rows.length);
      }else check(!r.blocked&&!r.before);
      check(typeof r.paused==='boolean');
      check(r.pre.length===50&&[1,2].includes((p.start-r.pre.at(-1)[0])/M-1));
      series(r.pre,r.pre[0][0]);series(r.rows,p.start);
      const out=result(r),events=news(r);
      check(r.rows.length<=p.ttl&&out.state!=='gap'&&(active(r)||out.state==='expired'||out.time+M===end(r)));
      check(Array.isArray(r.seen)&&r.seen.length===events.length&&r.seen.every((t,i)=>
        Number.isSafeInteger(t)&&t>=due(events[i])&&t<8640000000000000));
      check(Number.isInteger(r.read)&&r.read>=0&&r.read<=events.length);
      if(r.alt!==null){
        check(active(r)&&r.alt.length>=r.rows.length&&r.alt.length<=p.ttl);
        series(r.alt,p.start);check(r.rows.some((b,i)=>str(b)!==str(r.alt[i])));
      }
    }
    if(arr.filter(pending).length>8)throw Error('Лимит в 8 активных планов. Дождись завершения одного из них.');
    return arr;
  }
  function decode(s){
    check(s.length<=6000000);
    const obj=JSON.parse(s);check(obj.format===fmt);
    return validate(obj.plans);
  }
  const encode=plans=>str({format:fmt,plans});
  function fallback(reason){
    memory=true;warn=reason+' Изменения только в этой вкладке. Скачай копию JSON до закрытия.';
  }
  function sync(){
    if(memory)return;
    try{
      const value=localStorage.getItem(key);
      if(value===raw)return;
      if(value===null){fallback('Хранилище очищено.');return}
      const data=decode(value);
      list=data;raw=value;errors.clear();
    }catch{fallback('Хранилище недоступно или повреждено. Старую запись не меняем.')}
  }
  function save(plans){
    validate(plans);
    const s=encode(plans);check(s.length<=6000000);
    if(!memory){
      try{
        if(localStorage.getItem(key)!==raw)throw Error();
        localStorage.setItem(key,s);
        if(localStorage.getItem(key)!==s)throw Error();
        raw=s;
      }catch{fallback('Запись не подтверждена.')}
    }
    list=plans;paint();signal();
  }
  function exclusive(job,skip=false){
    const run=()=>{sync();return job()};
    return memory?run():navigator.locks.request(key,{ifAvailable:skip},lock=>{
      if(!lock){$('Info').textContent='Сверка уже идёт в другой вкладке.';return}
      return run();
    });
  }
  async function capture(coin,p,pre,abort,source=null){
    return exclusive(()=>{
      if(abort.aborted||Date.now()>=p.start)throw Error('Минута сменилась. Повтори фиксацию.');
      const id=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('');
      if(source&&list.some(r=>r.source?.id===source.id&&r.p.side===p.side))throw Error('Этот вариант уже в списке «Планы».');
      const r={id,coin,p,pre,source,rows:[],seen:[],read:0,alt:null,paused:false};
      save([r,...list]);return id;
    });
  }
  function extend(r,rows,now){
    if(r.rows.some((b,i)=>str(b)!==str(rows[i])))return {...r,alt:rows};
    const out=PlanEngine.evaluate(r.p,rows,r.p.start+rows.length*M);
    if(out.state==='gap')throw Error('Разрыв M1');
    const stop=['wait','return','expired'].includes(out.state)?rows.length:(out.time-r.p.start)/M+1;
    const next={...r,rows:rows.slice(0,stop)};
    next.seen=news(next).map((e,i)=>r.seen[i]??now);
    return next;
  }
  function status(r){
    if(!r)return 'Запись недоступна.';
    const cut=r.rows.length?'Проверено до '+stamp(end(r)):'Первая M1 ещё не проверена';
    const info=r.blocked?'До старта задеты граница отмены или цель. План не активирован.':r.source&&!r.before&&!errors.has(r.id)&&!r.paused?'Ждём сверки до старта':r.paused?'На паузе. Продолжить можно в списке планов.':r.alt?'Данные изменились. Проверка остановлена.':errors.get(r.id)||'';
    const left=Math.min(r.p.ttl,Math.floor((Date.now()-SETTLE_MS-r.p.start)/M))-r.rows.length;
    const delay=active(r)&&left>0?'По часам устройства осталось проверить до '+left+' мин':'';
    return [cut,info,delay,memory?warn:'Сохранено в браузере'].filter(Boolean).join(' · ');
  }
  async function run(id=null,automatic=false){
    if(running)throw Error('Проверка уже идёт.');
    running=true;paint();$('Info').textContent='Сверяем M1…';
    const ctrl=new AbortController(),timeout=setTimeout(()=>ctrl.abort(),18000);
    try{
      await exclusive(async()=>{
        const batch=list.filter(r=>(!id||r.id===id)&&pending(r));
        if(!batch.length){$('Info').textContent='Нет планов для проверки.';return}
        const ctx=window.planContext(),now=await ctx.clock(ctrl.signal),began=performance.now();
        const limit=Math.floor((now-SETTLE_MS)/M)*M;
        let added=0,failed=0;
        for(const r of batch){
          if(automatic&&(!auto||document.hidden))break;
          try{
            const to=Math.min(limit,r.p.start+r.p.ttl*M);
            if(to<end(r)&&r.rows.length)throw Error('Время биржи отстаёт.');
            if(to<=end(r)&&!errors.has(r.id))continue
            if(to<=r.p.start)continue;
            let rows=await ctx.candles(r.coin,r.source&&!r.before?r.source.T:r.p.start,to,ctrl.signal);
            let base=r;
            if(r.source&&!r.before){
              const before=rows.filter(b=>b[0]<r.p.start);
              const blocked=Scenario.guard(r.p,before);
              base={...r,before,blocked};
              if(blocked){
                errors.delete(r.id);save(list.map(x=>x.id===r.id?base:x));continue;
              }
              rows=rows.slice(before.length);
            }
            const next=extend(base,rows,now+Math.max(0,Math.floor(performance.now()-began)));
            errors.delete(r.id);
            save(list.map(x=>x.id===r.id?next:x));
            if(!result(r).confirmed&&result(next).confirmed)FlowUI.confirm(next,result(next).confirmed);
            if(next.alt)failed++;else added+=next.rows.length-r.rows.length;
          }catch(e){
            if(ctrl.signal.aborted||/HTTP 429|HTTP 418/.test(e.message))throw e;
            failed++;errors.set(r.id,'Сверка не выполнена. '+e.message);
          }
        }
        $('Info').textContent='Новых M1 за все планы — '+added+'. '+(failed?'Требуют внимания — '+failed+'.':'');
      },true);
    }catch(e){
      const msg='Сверка не выполнена. '+(ctrl.signal.aborted?'Истекло время запроса.':e.message);
      $('Info').textContent=msg;
      for(const r of list)if((!id||id===r.id)&&pending(r))errors.set(r.id,msg);
    }finally{clearTimeout(timeout);running=false;paint();signal()}
  }
  function node(parent,kind,text,cls=''){
    const n=document.createElement(kind);n.className=cls;n.textContent=text;parent.append(n);return n;
  }
  function button(row,title,job){
    const btn=node(row,'button',title);
    btn.disabled=running;
    btn.onclick=async()=>{try{await job()}catch(e){$('Info').textContent=e.message}};
  }
  function paint(){
    let unread=0,attention=0;
    $('Cards').replaceChildren();
    for(const r of list){
      const events=news(r),box=node($('Cards'),'article',''),head=node(box,'div','','wRow');
      const n=events.length-r.read;
      unread+=n;if(r.blocked||r.alt||errors.has(r.id))attention++;
      node(head,'b',r.coin+' · '+(r.p.side===1?'Лонг':'Шорт'));
      node(head,'span',r.blocked?'Сценарий снят до старта':tags[result(r).state],n?'wNews':'');
      node(box,'div',(r.imported?'Из копии · ':'')+stamp(r.p.start)+' '+Workspace.zone()+' · '+r.rows.length+' / '+r.p.ttl+' мин · M5 '+r.p.trigger+' · отмена '+r.p.stop,'wMeta');
      node(box,'div',status(r),r.alt||errors.has(r.id)?'wWarn':'wMeta');
      if(r.alt){
        const i=r.rows.findIndex((b,i)=>str(b)!==str(r.alt[i]));
        const other=PlanEngine.evaluate(r.p,r.alt,r.p.start+r.alt.length*M);
        node(box,'div','Пересмотр в '+stamp(r.rows[i][0])+'. По новой версии — '+tags[other.state]+'. Обе версии в копии JSON.','wWarn');
        node(box,'div','OHLCV было '+r.rows[i].slice(1).join(' / ')+' → стало '+r.alt[i].slice(1).join(' / '),'wMeta');
      }
      events.forEach((e,i)=>{
        const late=r.seen[i]>=due(e)+M;
        node(box,'div',stamp(e.time)+' · '+tags[e.state]+(late?' · обнаружено позже ':' · замечено ')+stamp(r.seen[i],true),i>=r.read?'wNews':'wMeta');
      });
      const row=node(box,'div','','wRow');
      button(row,'На график',()=>{$('Desk').close();window.dispatchEvent(new CustomEvent('watch-open',{detail:r.id}))});
      if(r.source)button(row,'Событие '+stamp(r.source.T).slice(11),()=>window.dispatchEvent(new CustomEvent('scenario',{detail:{src:r.source,editable:false}})));
      if(active(r)&&!r.alt&&!r.blocked)button(row,r.paused?'Продолжить':'Пауза',()=>exclusive(()=>{
        errors.delete(r.id);save(list.map(x=>x.id===r.id?{...x,paused:!r.paused}:x));
      }));
      if(n)button(row,'Прочитано · '+n,()=>exclusive(()=>save(list.map(x=>x.id===r.id?{...x,read:Math.max(x.read,events.length)}:x))));
    }
    const count=list.filter(pending).length;
    $('Run').disabled=running||!count;$('Backup').disabled=!list.length;$('Load').disabled=running||auto;
    $('Count').textContent=(attention||warn?'! ':'')+(unread?'+'+unread:count);
    $('Open').classList.toggle('attn',!!unread);
    $('Open').classList.toggle('fault',!!attention||!!warn);
    $('Open').title='Планы в работе — '+count+', новых событий — '+unread+', ошибок — '+attention;
    $('Alert').textContent=warn;
    $('Mode').textContent=(auto?(document.hidden?'На паузе':'Авто включено'):'Вручную')+' · в работе '+count+' / 8';
    $('Auto').textContent=auto?'Остановить авто':'Включить авто';
    $('Auto').setAttribute('aria-pressed',String(auto));$('Auto').disabled=!count&&!auto;
  }
  function tick(){
    clearTimeout(timer);
    if(!auto||document.hidden)return;
    if(!running&&list.some(pending))run(null,true);
    timer=setTimeout(tick,M-(Date.now()+M-SETTLE_MS-2000)%M);
  }
  function open(){sync();paint();window.dispatchEvent(new Event('draft-list'));$('Desk').showModal()}
  $('Open').onclick=open;
  $('Close').onclick=()=>$('Desk').close();
  $('Run').onclick=()=>run();
  $('Auto').onclick=()=>{auto=!auto;paint();tick()};
  $('Backup').onclick=()=>{
    const a=document.createElement('a');a.download='Enot_watch_'+Date.now()+'.json';
    a.href=URL.createObjectURL(new Blob([encode(list)],{type:'application/json'}));
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  $('Load').onclick=()=>$('File').click();
  $('File').onchange=async()=>{
    const f=$('File').files[0];$('File').value='';if(!f||auto)return;
    try{
      check(f.size<=8000000);
      const data=decode(await f.text());
      await exclusive(()=>{
        check(!auto);
        const fresh=data.filter(r=>!get(r.id)).map(r=>({...r,imported:true}));
        if(fresh.length)save([...fresh,...list]);
        $('Info').textContent='Добавлено — '+fresh.length+'. Уже есть — '+(data.length-fresh.length)+'. Существующие планы оставлены без изменений.';
      });
    }catch(e){$('Info').textContent='Импорт отклонён. Проверь формат и число активных планов.'}
  };
  document.addEventListener('visibilitychange',()=>{sync();paint();signal();tick()});
  window.addEventListener('online',tick);
  window.addEventListener('storage',e=>{if(!e.key||e.key===key){sync();paint();signal()}});
  sync();
  if(!navigator.locks)fallback('Нет блокировки записи между вкладками.');
  paint();
  return {get,open,capture,run,status};
})();
