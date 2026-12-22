'use strict';
const CardUI=(()=>{
  const $=id=>document.getElementById('a'+id), put=(id,value)=>$(id).textContent=value;
  const names={none:'Нет решения',planned:'План записан',wait:'Жду',skip:'Пропускаю',cancel:'План отменён',note:'Заметка',correction:'Уточнение',plan:'Учебный план'};
  function download(obj,file){
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}));
    a.download=file+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
  }
  function describe(p){
    return 'Вход '+p.entry+' · Стоп '+p.stop+' · Риск '+p.risk+' USDT\nЦель '+p.target+' ('+p.share+'%)'+(p.target2?' · '+p.target2+' ('+(100-p.share)+'%)':'')+' · '+p.minutes+' мин\n'+p.reason+'\nОтмена — '+p.invalidation;
  }
  function message(e){
    return e instanceof SyntaxError?'Файл повреждён. Журнал не изменён.':e.name==='QuotaExceededError'?'Недостаточно места. Выгрузите копию.':e.name==='SecurityError'?'Браузер запретил локальное хранение.':e instanceof TypeError?'Не удалось проверить формат данных.':e.message;
  }
  let generation=0;
  async function open(context,signal,resolve,jump){
    const id=++generation,dialog=$('Decision'),storageId='hq.practice.v1:'+location.pathname;
    const current=()=>id===generation&&dialog.open;
    if(!dialog.open)dialog.showModal();
    const kind=signal.kind,archived=kind==='cancel';
    put('Title',context.symbol+' · '+(context.side>0?'Лонг':'Шорт'));
    put('Moment',Workspace.stamp(context.asOf)+' '+Workspace.zone());
    put('State',archived?'Сценарий отменён':kind==='wait'?'Ждём подтверждения':'Реакция на ретесте');
    put('Why',$('Reason').textContent+(archived?' Дальнейшее ожидание по A1 прекращено.':''));
    put('Price',signal.close??'—');put('Range',signal.m15Zone?.join(' – ')??'—');
    put('Relative',context.symbol==='BTCUSDT'||context.spread===null?'—':context.spread.toLocaleString('ru-RU',{maximumFractionDigits:2,signDisplay:'exceptZero'})+' п.п.');
    const commands=['Wait','Skip','Cancel','Make','Note','Fix','Backup','Restore','Saved'];
    let raw=null,row,book,archive,action,loading=true;
    const disable=flag=>{for(const k of commands)$(k).disabled=flag;$('Confirm').disabled=flag};
    disable(true);$('SaveCard').disabled=true;$('Edit').hidden=true;$('PlanView').hidden=true;
    $('History').replaceChildren();$('Saved').replaceChildren();put('Total','');put('MyState','');put('Notice','Проверяю снимок…');
    $('CloseCard').onclick=()=>{
      if($('Edit').hidden||confirm('Закрыть карточку и сбросить незаписанный текст?'))dialog.close();
    };
    dialog.oncancel=e=>{if(!$('Edit').hidden){e.preventDefault();discard()}};
    function discard(){$('Edit').hidden=true;put('EditError','');disable(false);paint()}
    function paint(){
      row=book.rows.find(r=>Cards.key(r.context)===Cards.key(context))||
        {mode:'practice',outcomeVisible:true,context,card:archive,events:[]};
      const {state,plan}=Cards.replay(row),final=['cancel','skip'].includes(state);
      put('MyState',names[state]);
      $('Wait').hidden=final||archived;$('Skip').hidden=final||!!plan;
      $('Cancel').hidden=final||!plan;$('Make').hidden=final||!!plan||archived;
      $('Fix').hidden=!row.events.length;
      $('PlanView').hidden=!plan;
      if(plan)put('PlanView','Исходный план · зафиксирован\n'+describe(plan));
      $('History').replaceChildren(...row.events.slice().reverse().map(e=>{
        const node=document.createElement('div'),d=e.data;
        node.textContent='#'+e.seq+' · '+Workspace.stamp(e.at,true)+' '+Workspace.zone()+' · '+
          (e.type==='decision'?names[d.choice]+' — '+d.reason:names[e.type]+(d.ref?' к #'+d.ref:'')+(d.text?' — '+d.text:''));
        return node;
      }));
      put('Total','Записей по этапам · '+book.rows.length);
      $('Saved').replaceChildren(new Option('Открыть сохранённый этап…',''),...book.rows.map((r,i)=>
        new Option(r.context.symbol+' · '+Workspace.stamp(r.context.asOf)+' · '+r.context.stage+' · '+names[Cards.replay(r).state],String(i))));
      $('Saved').hidden=!book.rows.length;$('Backup').disabled=!book.rows.length;
    }
    function edit(next){
      disable(true);$('Confirm').disabled=false;
      action=next;$('Edit').reset();$('Edit').hidden=false;
      $('PlanFields').hidden=next!=='plan';$('RefLabel').hidden=next!=='correction';
      put('Notice','');put('EditError','');put('Action',names[next]);
      put('Label',next==='note'||next==='correction'?'Текст':'Причина');
      put('Confirm',next==='plan'?'Зафиксировать план':'Записать');
      $(next==='plan'?'Entry':next==='correction'?'Ref':'Text').focus();
    }
    function copyDate(at){
      put('LastCopy',at?'Копия создана '+Workspace.stamp(at,true)+' '+Workspace.zone():'Дата выгрузки неизвестна');
    }
    function commit(next){
      raw=Cards.save(localStorage,storageId,raw,next);book=next;
      discard();put('Notice','Записано в учебный журнал.');
    }
    put('LastCopy','');
    try{
      archive=await Cards.archive(context,signal);
      if(!current())return;
      $('SaveCard').onclick=()=>download({context,card:archive},context.caseId+'-'+context.stageIndex+'-archive');
      $('SaveCard').disabled=false;
      raw=localStorage.getItem(storageId);
      book=raw===null?{format:Cards.format,rows:[]}:await Cards.validate(JSON.parse(raw),resolve);
      if(!current())return;
      loading=false;disable(false);paint();copyDate(+localStorage.getItem(storageId+'.copy'));put('Notice','');
    }catch(e){if(current())put('Notice',message(e));return}
    $('Saved').onchange=()=>{
      if($('Saved').value==='')return;
      const v=jump(book.rows[+$('Saved').value].context);
      return open(v.context,v.signal,resolve,jump);
    };
    for(const [btn,event] of Object.entries({Wait:'wait',Skip:'skip',Cancel:'cancel',Make:'plan',Note:'note',Fix:'correction'}))
      $(btn).onclick=()=>edit(event);
    $('Discard').onclick=discard;
    $('Edit').onsubmit=e=>{
      e.preventDefault();
      if(!current()||loading||$('Edit').hidden)return;
      const text=$('Text').value,val=k=>$(k).value.trim().replace(',','.');
      try{
        let type=action,data;
        if(action==='plan')data={entry:val('Entry'),stop:val('Stop'),target:val('Goal'),target2:val('Goal2')||null,
          risk:val('Risk'),share:+val('Share'),minutes:+val('Minutes'),invalidation:$('Void').value,reason:text};
        else if(action==='note')data={text};
        else if(action==='correction')data={text,ref:+val('Ref')};
        else{type='decision';data={choice:action,reason:text}}
        const next=Cards.append(row,type,data);
        commit({format:Cards.format,rows:[next,...book.rows.filter(r=>r!==row)]});
      }catch(err){put('EditError',message(err))}
    };
    $('Backup').onclick=async()=>{
      try{
        if(localStorage.getItem(storageId)!==raw)throw Error('Журнал изменился. Откройте карточку заново.');
        const createdAt=Date.now(),snapshot=book;
        const hash=await Cards.digest(snapshot);
        if(!current()||snapshot!==book||localStorage.getItem(storageId)!==raw)return;
        download({format:'hq.backup.v1',createdAt,hash,book:snapshot},'A1-practice-'+createdAt);
        copyDate(createdAt);put('Notice','Копия подготовлена. Проверьте файл в загрузках.');
        try{localStorage.setItem(storageId+'.copy',String(createdAt))}catch{}
      }catch(e){put('Notice',message(e))}
    };
    $('Restore').onclick=()=>{$('File').value='';$('File').click()};
    $('File').onchange=async()=>{
      const file=$('File').files[0];if(!file||loading)return;
      loading=true;disable(true);
      try{
        if(file.size>12000000)throw Error('Файл больше 12 МБ.');
        const data=JSON.parse(await file.text());if(!current())return;
        if(data.card?.mode==='archive'){
          const found=resolve(data.context);
          if(!found||JSON.stringify(found.context)!==JSON.stringify(data.context)||
            JSON.stringify(await Cards.archive(found.context,found.signal))!==JSON.stringify(data.card))throw Error('Архивная карточка не совпала.');
          if(!current())return;
          const v=jump(found.context);
          return open(v.context,v.signal,resolve,jump);
        }
        if(data.format!=='hq.backup.v1'||!Number.isSafeInteger(data.createdAt)||data.createdAt<1||
          data.createdAt>8640000000000000||!data.book||await Cards.digest(data.book)!==data.hash)
          throw Error('Повреждена копия или выбран другой файл.');
        const merged=Cards.merge(book,await Cards.validate(data.book,resolve));
        if(!current())return;
        const count=merged.rows.length-book.rows.length;
        if(count){
          const fresh=book.rows.length===0;
          commit(merged);
          if(fresh){
            copyDate(data.createdAt);
            try{localStorage.setItem(storageId+'.copy',String(data.createdAt))}catch{}
          }
        }
        put('Notice',count?'Добавлено этапов — '+count:'Все записи уже есть.');
      }catch(e){if(current())put('Notice',message(e))}
      finally{if(current()){loading=false;disable(false);paint()}}
    };
  }
  return {open};
})();
