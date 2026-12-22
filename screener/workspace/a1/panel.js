'use strict';
(()=>{
  const raw=/*A1_BARS*/{}, $=id=>document.getElementById(id), view=$('aLab');
  const stamp=t=>Workspace.stamp(t).slice(5).replace(/^(\d\d)-(\d\d)/,'$2.$1');
  const px=n=>Math.abs(n).toLocaleString('ru-RU',{maximumFractionDigits:precision[x.coin]});
  const band=z=>[z.near,z.far].map(Math.abs).sort((a,b)=>a-b).map(px).join(' – ');
  const choices=$('aCases'),filter=$('aFilter'),all=[],matrix={},flow={};
  const precision={BTC:1,ETH:2,SOL:3,XRP:4,DOGE:5,LINK:3},coinFilter=$('aCoin');
  let tf,index,steps,x,chart,shown=[],last;
  const names={sweep:'Нет свипа',jump:'Перескок H4',pivot:'Нет опоры',level:'Нет уровня CHoCH',broken4:'Слом зоны H4',broken1:'Слом свипа',
    timeout1:'Истекли 12 часов',timeout15:'Истекли 4 часа',used:'Зона уже пройдена',nozone:'Нет зоны M15',weak:'Нет реакции',
    jump15:'Перескок M15',reaction:'Есть реакция',pending:'Нет продолжения в архиве'};
  function milestones(e){
    const long=e.side>0;
    const s=[{label:'Зона H4',t:e.zone.t,tf:240,info:'Сформировался зазор между первой и третьей свечой. Границы '+band(e.zone)+' USDT.'}];
    if(e.sweep)s.push({label:'Свип H1',t:e.touch,tf:60,info:'Цена прошла за '+(long?'минимум ':'максимум ')+px(e.pivot.lo)+' до '+px(e.low)+' и вернулась за уровень к закрытию часа.'});
    if(e.confirm)s.push({label:'CHoCH на H1',t:e.confirm,tf:60,info:'Час закрылся '+(long?'выше ':'ниже ')+px(e.level.hi)+'. '+(e.fvg?'Зона M15 — '+band(e.fvg)+' USDT.':'Опорная зона M15 не сформировалась.')});
    const reason={
      jump:'Час открылся и остался за дальней границей зоны. Касания не было.',
      sweep:'На первой встрече с зоной нет одновременно выхода за экстремум и закрытия обратно в течение часа.',
      pivot:'Перед встречей с зоной не подтверждён часовой экстремум для свипа.',
      level:'После проверки свипа нет ранее подтверждённого противоположного экстремума H1 для CHoCH.',
      broken4:'Свеча H4 закрылась за дальней границей исходной зоны.',
      broken1:'Часовая свеча закрылась за экстремумом свипа '+px(e.low)+'.',
      timeout1:'За следующие 12 часов ни одна свеча H1 не закрылась за уровнем смены структуры.',
      timeout15:'После CHoCH прошло 16 свечей M15. Цена не вернулась к зоне в отведённое время.',
      used:e.early?'В '+stamp(e.early)+' цена уже достигла или перескочила зону M15 до подтверждения. Повторный тест не учитываем.':'',
      nozone:'Между свипом и подтверждением не возникла новая FVG на M15. Ждать возврата некуда.',
      jump15:'Цена перескочила зону M15 целиком. Ретест не засчитан.',
      weak:'На первом возврате свеча M15 не закрылась за ближней границей в нужную сторону.',
      reaction:e.fvg?'Первый возврат в зону '+band(e.fvg)+'. Свеча M15 закрылась '+(long?'выше ':'ниже ')+px(e.fvg.near)+' на '+px(matrix[e.coin][15].find(r=>r[0]+900000===e.at)[4])+'. Условия A1 выполнены. Торговое преимущество не проверено.':'',
      pending:'Данные месяца закончились. Исход этого наблюдения неизвестен.'
    };
    const title=e.code==='reaction'?'Ретест M15':e.code==='pending'?'Конец архива':'Отмена';
    s.push({label:title,t:e.at,tf:e.code==='broken4'?240:e.confirm||e.code==='pending'?15:60,info:reason[e.code],final:true});
    return s;
  }
  function buildList(){
    for(const [coin,source] of Object.entries(raw)){
      flow[coin]=Flow.index(source);
      const rows=source.map(r=>r.slice(0,6));
      matrix[coin]=A1.series(rows);
      coinFilter.add(new Option(coin,coin));
      for(const e of A1.detect(rows)){
        if(e.at>=Date.UTC(2025,2,1)&&e.at<Date.UTC(2025,5,1)&&e.code!=='pending')all.push({...e,coin});
      }
    }
    all.sort((a,b)=>a.at-b.at||a.coin.localeCompare(b.coin));
    x=all.find(e=>e.code==='reaction'&&e.coin==='ETH')||all[0];
  }
  function refresh(){
    const scope=all.filter(e=>!coinFilter.value||e.coin===coinFilter.value);
    const saved=filter.value;
    filter.replaceChildren();
    for(const [id,label,fn] of [['reaction','Реакции',e=>e.code==='reaction'],['test','Ретесты',e=>e.test],['confirm','CHoCH',e=>e.confirm],['sweep','Свипы',e=>e.sweep],['reject','Отмены',e=>e.code!=='reaction'],['all','Все',()=>true]]){
      const count=scope.filter(fn).length;
      if(count){filter.add(new Option(label+' · '+count,id));filter.lastChild.matchesCase=fn}
    }
    if([...filter.options].some(o=>o.value===saved))filter.value=saved;
    const hits=scope.filter(e=>e.code==='reaction');
    const days=new Set(hits.map(e=>Math.floor(e.at/86400000))).size;
    $('aCount').textContent='Март – май 2025 · '+scope.length+' завершено · '+hits.length+' реакц. за '+days+' дн. UTC';
    shown=scope.filter(filter.selectedOptions[0].matchesCase);
    choices.replaceChildren(...shown.map((e,i)=>new Option(e.coin+' · '+stamp(e.at)+' · '+names[e.code],i)));
    choose(Math.max(0,shown.indexOf(x)));
  }
  function choose(i){
    x=shown[i];choices.selectedIndex=i;
    $('aPrev').disabled=i===0;$('aNext').disabled=i===shown.length-1;
    steps=milestones(x);go(steps.length-1);
  }
  function go(i){index=i;tf=steps[i].tf;render()}
  function quote(bar){
    const r=bar||last;
    $('aTicker').textContent=r?stamp(r.t)+'   O '+px(r.o)+'   H '+px(r.h)+'   L '+px(r.l)+'   C '+px(r.c):'';
  }
  const pct=new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2,minimumFractionDigits:2,signDisplay:'exceptZero'});
  const money=new Intl.NumberFormat('ru-RU',{notation:'compact',maximumFractionDigits:2});
  function metric(id,value,fmt,signed=false){
    const node=$(id);
    node.textContent=value===null?'—':fmt(value);
    node.title=value===null?'Нет данных':value.toLocaleString('ru-RU',{maximumFractionDigits:8});
    node.className=signed&&value!==null?(value>0?'up':value<0?'down':''):'';
  }
  const identity=e=>['A1',e.coin,e.side,e.zone.t].join('-');
  function resolve(ref){
    const e=all.find(v=>identity(v)===ref.caseId);
    if(!e||![15,60,240].includes(ref.chartMinutes)||!Number.isInteger(ref.stageIndex))return null;
    const step=milestones(e)[ref.stageIndex];
    if(!step||step.t!==ref.asOf)return null;
    return describe(e,ref.stageIndex,ref.chartMinutes,step,Flow.snapshot(flow[e.coin],flow.BTC,step.t));
  }
  function jump(ref){
    x=all.find(v=>identity(v)===ref.caseId);
    coinFilter.value='';filter.value='all';refresh();
    index=ref.stageIndex;tf=ref.chartMinutes;render();
    return resolve(ref);
  }
  function describe(x,index,tf,step,comp){
    const T=step.t,pair=x.coin;
    const record={schema:'hq.context.v1',mode:'archive',source:'Binance USD-M 2025-02..05 M1 checked M5',
      rules:'A1@62717aa40f446a9c707b3ba023813eece909b5b7',symbol:pair+'USDT',benchmark:'BTCUSDT',
      caseId:['A1',pair,x.side,x.zone.t].join('-'),stage:step.label,stageIndex:index,side:x.side,
      zoneAt:x.zone.t,zone:[x.zone.near,x.zone.far].map(Math.abs),asOf:T,receivedAt:null,
      hourStart:T-3600000,dayStart:Math.floor((T-1)/86400000)*86400000,barMs:900000,
      chartClose:Math.floor(T/(tf*60000))*tf*60000,chartMinutes:tf,units:{change:'%',turnover:'USDT',delta:'USDT',vwap:'USDT',spread:'pp'},
      ...comp,missing:[]};
    for(const k of ['coin','btc'])for(const [key,v] of Object.entries(comp[k]))if(v===null)record.missing.push(k+'.'+key);
    if(comp.spread===null)record.missing.push('spread');
    const done=step.final||T===x.at;
    const kind=done?(x.code==='reaction'?'reaction':'cancel'):'wait';
    const showZone=x.confirm&&x.confirm<=T&&x.fvg;
    const close=flow[pair].get(T-900000)?.[4];
    const signal={kind,code:done?x.code:null,
      m15Zone:showZone?[x.fvg.near,x.fvg.far].map(Math.abs).sort((a,b)=>a-b).map(n=>n.toFixed(precision[pair])):null,
      close:close==null?null:close.toFixed(precision[pair]),edge:'not_tested'};
    return {context:record,signal};
  }
  function context(step){
    const T=step.t,pair=x.coin,comp=Flow.snapshot(flow[pair],flow.BTC,T);
    $('aCut').textContent='Этап · '+stamp(T)+' '+Workspace.zone();
    $('aAsset').textContent=pair;
    $('aBenchmark').hidden=$('aVs').hidden=pair==='BTC';
    metric('aVs',comp.spread,v=>pair+' − BTC  '+pct.format(v)+' п.п.',true);
    for(const [prefix,sym,row] of [['a',pair,comp.coin],['aB','BTC',comp.btc]]){
      metric(prefix+'Move',row.change,v=>pct.format(v)+'%',true);
      metric(prefix+'Turn',row.turnover,v=>money.format(v));
      metric(prefix+'Delta',row.delta,v=>(v>0?'+':'')+money.format(v),true);
      metric(prefix+'Vwap',row.vwap,v=>v.toLocaleString('ru-RU',{maximumFractionDigits:precision[sym]}));
    }
    const {context:record,signal}=describe(x,index,tf,step,comp);
    $('aCard').onclick=()=>CardUI.open(record,signal,resolve,jump);
    $('aExport').onclick=()=>{
      const link=document.createElement('a');
      link.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));
      link.download=record.caseId+'-'+T+'-'+record.stageIndex+'.json';
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),5000);
    };
  }
  function render(){
    const s=steps[index],end=s.t;
    $('aZone').textContent=Workspace.zone();
    $('aPair').textContent=x.coin+' / USDT';
    $('aBias').textContent=x.side>0?'Лонг':'Шорт';
    $('aBias').className=x.side>0?'up':'down';
    $('aSteps').replaceChildren(...steps.map((a,i)=>{
      const b=document.createElement('button'),num=document.createElement('b'),title=document.createElement('span'),date=document.createElement('small');
      b.setAttribute('aria-current',String(i===index));
      num.textContent=i+1;title.textContent=a.label;date.textContent=stamp(a.t);
      title.append(date);b.append(num,title);b.onclick=()=>go(i);
      return b;
    }));
    $('aHeadline').textContent=s.final?names[x.code]:s.label;
    $('aReason').textContent=s.info;
    $('aStep').disabled=index===steps.length-1;$('aStart').disabled=index===0;
    for(const el of $('aTf').children)el.classList.toggle('on',+el.dataset.min===tf);
    const interval=tf*60000;
    const bars=matrix[x.coin][tf].filter(b=>b[0]+interval<=end).slice(-160).map(([t,o,h,l,c,v])=>({t,o,h,l,c,v}));
    last=bars.at(-1);context(s);
    $('aClock').textContent='Последнее закрытие · '+stamp(last.t+interval)+' '+Workspace.zone()+' · '+tf+'м';
    const lines=[];
    $('aLegend').replaceChildren();
    function add(label,color,values){
      const node=document.createElement('span');node.style.color=color;
      node.textContent='━ '+label+'  '+values.map(Math.abs).sort((a,b)=>a-b).map(px).join(' – ');
      $('aLegend').append(node);
      for(const level of values)lines.push({price:Math.abs(level),color});
    }
    add('H4','#b09aff',[x.zone.near,x.zone.far]);
    if(index&&x.sweep&&x.level)add('CHoCH','#e5b75d',[x.level.hi]);
    if(x.confirm&&end>=x.confirm&&x.fvg)add('M15','#46d6c5',[x.fvg.near,x.fvg.far]);
    const points=[];
    const point=(t,text,color)=>{
      if(t&&t<=end&&t%interval===0&&t-interval>=bars[0].t)points.push({time:(t-interval)/1000,text,color,shape:'circle',position:'aboveBar',size:0.65});
    };
    point(x.zone.t,'H4','#b09aff');
    if(index)point(x.sweep||x.touch,x.sweep?'Свип':'Тест','#b09aff');
    point(x.confirm,'CHoCH','#e5b75d');
    if(s.final&&x.test)point(x.test,'Ретест','#46d6c5');
    chart.setData(bars,tf+'m',precision[x.coin]);
    chart.study(lines,points);quote(null);
  }
  $('aShow').onclick=()=>{
    if(!all.length)buildList();
    view.showModal();
    if(!chart)chart=window.createChart($('aPlot'),quote);
    refresh();
  };
  $('aInfo').onclick=()=>$('aGuide').showModal();
  $('aBack').onclick=()=>view.close();
  $('aTf').onclick=e=>{if(e.target.dataset.min){tf=+e.target.dataset.min;render()}};
  $('aPrev').onclick=()=>choose(choices.selectedIndex-1);
  $('aNext').onclick=()=>choose(choices.selectedIndex+1);
  $('aStart').onclick=()=>go(0);$('aStep').onclick=()=>go(index+1);
  choices.onchange=()=>choose(choices.selectedIndex);coinFilter.onchange=filter.onchange=refresh;
  if(document.body)mountBlind(raw,/*M1_DATA*/{});
})();
