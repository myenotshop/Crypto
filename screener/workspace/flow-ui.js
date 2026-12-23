'use strict';
const FlowUI=(()=>{
  const archive=/*FLOW_ARCHIVE*/{},prefix=Workspace.prefs+':flow1:',M=60000;
  const $=id=>document.getElementById(id),stamp=Workspace.stamp;
  const titles={tape:'Лента · 10 с',cvd:'Δ CVD · 15м',spot:'Спот · 5м',oi:'Δ OI · 15м'};
  const pending=new Map(),fallback=new Map(),fault=new Map(),boxes=new Map();
  const fmt=x=>x.toLocaleString('ru-RU',{maximumFractionDigits:2,signDisplay:'exceptZero'});
  const key=(coin,T)=>coin+'-'+T;
  function read(id){
    if(fallback.has(id))return fallback.get(id);
    try{
      const s=localStorage.getItem(prefix+id);if(!s)return;
      const r=JSON.parse(s);
      if(!r||r.version!==1||key(r.coin,r.T)!==id||!Number.isSafeInteger(r.requested)||
        !r.errors||!r.arrived||!Flow.keys.every(k=>Number.isSafeInteger(r.arrived[k])&&
        r.arrived[k]>=r.requested&&(r[k]===null||Flow.ratio(r[k],k)!==null)))throw Error();
      return r;
    }catch{fault.set(id,'Хранилище недоступно или запись повреждена.')}
  }
  function records(){
    const all=new Set(fallback.keys());
    try{for(const s of Object.keys(localStorage))if(s.startsWith(prefix))all.add(s.slice(prefix.length))}catch{}
    return Array.from(all,read).filter(Boolean);
  }
  function paint(){
    for(const [el,v] of boxes)if(el.closest('dialog')?.open)draw(el,v);
    $('flowCount').textContent=records().length+' снимков'+(pending.size?' · запросов '+pending.size:'')+(fallback.size?' · только в памяти '+fallback.size:'');
  }
  function capture(coin,T,ref){
    const id=key(coin,T);
    if(pending.has(id)||read(id))return;
    const job=async()=>{
      if(read(id))return;
      const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),13500);
      try{
        const r=await FlowFeed.snapshot(coin,T,ref,ctrl.signal);
        try{
          const raw=JSON.stringify(r);
          if(localStorage.getItem(prefix+id)!==null)throw Error();
          localStorage.setItem(prefix+id,raw);
          if(localStorage.getItem(prefix+id)!==raw)throw Error();
          fault.delete(id);
        }catch{fallback.set(id,r);fault.set(id,'Только в памяти. Скачай снимки до закрытия.')}
      }finally{clearTimeout(timer)}
    };
    const task=navigator.locks?navigator.locks.request(prefix+id,job):job();
    pending.set(id,task);
    task.catch(e=>fault.set(id,'Нет снимка. '+e.message)).finally(()=>{pending.delete(id);paint()});
    paint();
  }
  function el(box,name,text,cls=''){
    const n=document.createElement(name);n.className=cls;n.textContent=text;box.append(n);return n;
  }
  function draw(box,{coin,T,market,ref,stage}){
    box.replaceChildren();
    const id=key(coin,T),r=market?read(id):archive[id];
    el(box,'b',stage+' · '+stamp(T).slice(11)+' '+Workspace.zone());
    if(!r){
      if(market){
        const btn=el(box,'button',pending.has(id)?'Загрузка…':'Проверить поток');
        btn.disabled=pending.has(id);btn.onclick=()=>capture(coin,T,ref);
      }else el(box,'small','Для этой границы нет архивного снимка.');
    }else{
      const grid=el(box,'div','','fGrid');
      for(const k of Flow.keys){
        const cell=el(grid,'div',''),x=Flow.ratio(r[k],k);
        el(cell,'small',titles[k]);
        el(cell,'b',x===null?'Нет данных':fmt(x*100)+'%',x===null?'fMiss':k==='oi'?'':x>0?'fBuy':x<0?'fSell':'');
        if(x!==null&&k!=='oi')el(cell,'small',fmt(r[k][0])+' USDT');
        if(x===null)el(cell,'small',r.errors?.[k]||'Нет сверки');
        if(market)el(cell,'small',stamp(r.arrived[k],true).slice(11));
      }
      const last=market?Math.max(...Object.values(r.arrived)):0;
      el(box,'small',market?'Получено '+stamp(last,true)+' · спустя '+Math.ceil((last-T)/1000)+' с. '+(last-T>=M?'Поздний снимок.':''):'Архив · фактическая задержка неизвестна.');
      const details=el(box,'details','');
      el(details,'summary','Как читать показатели');
      el(details,'p','Лента, CVD и спот показывают перевес агрессивных покупок или продаж в процентах оборота своего окна. Ниже указан перевес в USDT. Лента охватывает последние 10 секунд. CVD рассчитан по закрытым минутам фьючерса. Открытый интерес сравнивается по количеству контрактов от −20 до −5 минут. Рост сам по себе не указывает направление. Показатели не меняют условия плана.');
    }
    if(market&&fault.has(id))el(box,'small',fault.get(id),'fMiss');
  }
  function show(name,src,T,ref,stage){
    const box=$(name);box.hidden=!src||!T;
    if(box.hidden){boxes.delete(box);box.replaceChildren();return}
    const v={coin:src.coin,T,market:src.market,ref,stage};
    boxes.set(box,v);draw(box,v);
  }
  let queue=Promise.resolve();
  function confirm(r,T){
    if(!$('flowAuto').checked||!T||!r.source||document.hidden)return;
    queue=queue.then(async()=>{
      if(!$('flowAuto').checked||document.hidden)return;
      capture(r.coin,T,r.rows.find(b=>b[0]===T-M));
      await pending.get(key(r.coin,T));
    }).catch(()=>{});
  }
  $('flowAuto').checked=false;
  $('flowSave').onclick=()=>{
    const a=document.createElement('a');a.download='Enot_flow_'+Date.now()+'.json';
    a.href=URL.createObjectURL(new Blob([JSON.stringify({format:'enot-flow-1',items:records()})],{type:'application/json'}));
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  window.addEventListener('storage',e=>{if(e.key?.startsWith(prefix))paint()});
  window.addEventListener('draft-list',paint);
  paint();
  return {show,confirm};
})();
