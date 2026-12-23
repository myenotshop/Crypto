'use strict';
(()=>{
  const $=s=>document.getElementById('sc'+s),M=60000,fmt=n=>n.toLocaleString('ru-RU',{maximumFractionDigits:12,useGrouping:false});
  let selected,fromJournal=false,busy=false,request;
  function line(box,tag,txt){const el=document.createElement(tag);el.textContent=txt;box.append(el);return el}
  function card(src,editable){
    selected=src;fromJournal=editable;
    $('Desk').showModal();$('Options').replaceChildren();$('Error').textContent='';
    FlowUI.show('flowSignal',src,src.T,src.rows.at(-1),'При отборе');
    $('Title').textContent=src.coin+' · '+(src.market?'Событие рынка':'Архив');
    const a=Scenario.inspect(src);
    $('Stats').textContent=Workspace.stamp(src.T)+' '+Workspace.zone()+' · оборот '+a.ratio.toFixed(2)+'× · размах '+a.range.toFixed(2)+'% · типичный размах '+fmt(a.m);
    $('Origin').textContent=src.venue+' · '+src.version+' · замечено '+Workspace.stamp(src.at,true)+
      (src.fixed?' · зафиксировано '+Workspace.stamp(src.fixed,true):'')+(src.market?' · шаг '+fmt(src.tick):' · архивная точность');
    for(const c of a.choices){
      const box=line($('Options'),'article',''),long=c.side===1;
      line(box,'h3',long?'Лонг':'Шорт');
      if(!c.p){line(box,'p','Отказ. '+c.reason);continue}
      const p=c.p;
      for(const [k,v] of [['Закрытие M5',(long?'> ':'< ')+fmt(p.trigger)],['Возврат',fmt(p.low)+' – '+fmt(p.high)],['Отмена',fmt(p.stop)],['Цель 1',fmt(p.t1)],['Цель 2',fmt(p.t2)],['К цели 1',c.r.toFixed(2)+'R']]){
        const row=line(box,'div','');line(row,'span',k);line(row,'b',v);
      }
      if(editable){
        const button=line(box,'button',src.market?'Зафиксировать для проверки':'Разобрать по минутам');
        button.dataset.side=String(c.side);button.onclick=()=>use(src,c.side);
      }
    }
    $('Message').textContent=editable?(src.market?'При фиксации ещё раз сверим снимок и время. План начнётся со следующей полной M1. До сверки условий перед стартом статус предварительный.':'Разбор с момента закрытия сигнальной свечи. Дальнейшие минуты откроются пошагово.'):'Сохранённая версия. Повторная фиксация отключена.';
    if(editable&&src.market&&Date.now()>=src.T+5*M)$('Message').textContent='По часам устройства прошло 5 минут. При попытке фиксации проверим время биржи.';
  }
  async function use(src,side){
    if(busy||selected!==src||!fromJournal)return;
    const notify=id=>{
      $('Desk').close();
      window.dispatchEvent(new CustomEvent(id?'watch-open':'archive-scenario',{detail:id||{src,side}}));
    };
    if(!src.market){notify();return}
    busy=true;const ctrl=request=new AbortController(),tm=setTimeout(()=>ctrl.abort(),16000);
    $('Options').inert=true;$('Error').textContent='Сверка с биржей…';
    try{
      const ctx=window.planContext(),now=await ctx.clock(ctrl.signal);
      Scenario.gate(src,now);
      const end=Math.floor((now-SETTLE_MS)/M)*M;
      const rows=await ctx.candles(src.coin,src.T-65*M,end,ctrl.signal);
      const same=src.rows.every((b,i)=>b.every((v,k)=>v===rows[i]?.[k]));
      if(!same)throw Error('Свечи события пересмотрены. План не создан.');
      const fixed=await ctx.clock(ctrl.signal);
      Scenario.gate(src,fixed);
      if(fixed<now||Math.floor((fixed-SETTLE_MS)/M)*M!==end)throw Error('Граница минут сменилась. Повтори сверку.');
      const p=Scenario.choose(src,side,(Math.floor(fixed/M)+1)*M);
      if(Scenario.guard(p,rows.slice(65)))throw Error('До фиксации задеты отмена или первая цель.');
      if(ctrl.signal.aborted||selected!==src)return;
      const journal=Workspace.validate(JSON.parse(localStorage.getItem(Workspace.journal)));
      const hit=journal.ideas.find(x=>x.id===src.id);
      if(!hit||hit.state!=='open'||hit.noData||JSON.stringify(Scenario.make(hit,true))!==JSON.stringify(src))
        throw Error('Исходное наблюдение изменилось. Открой его заново.');
      const id=await Watch.capture(src.coin,p,rows.slice(-50),ctrl.signal,{...src,compiled:now,fixed});
      if(selected===src)notify(id);
    }catch(e){
      if(selected===src)$('Error').textContent=ctrl.signal.aborted?'Время запроса истекло.':e.message;
    }finally{clearTimeout(tm);busy=false;$('Options').inert=false}
  }
  $('Close').onclick=()=>$('Desk').close();
  $('Desk').addEventListener('close',()=>{request?.abort();selected=null});
  window.addEventListener('scenario',e=>card(e.detail.src,e.detail.editable));
})();
