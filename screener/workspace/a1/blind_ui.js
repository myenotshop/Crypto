'use strict';
function mountBlind(raw,minutes){
  const $=name=>document.getElementById('b'+name),put=(k,s)=>$(k).textContent=s;
  const dlg=$('Lab'),sheet=$('Sheet'),slot='hq.blind.v2:'+location.pathname;
  const engine=Blind.make(raw,A1,Flow,minutes),labels={watch:'Наблюдать',skip:'Пропустить',plan:'План'};
  const px=n=>n==null?'—':n.toFixed(3).replace('.',',');
  const signed=n=>n==null?'—':(n>0?'+':'')+n.toFixed(2).replace('.',',')+'%';
  function clock(t){
    const d=Math.round((t-Blind.origin)/60000),m=Math.abs(d);
    return (d<0?'−':d>0?'+':'')+Math.floor(m/60)+'ч '+String(m%60).padStart(2,'0')+'м';
  }
  const band=v=>v.map(px).join(' – ');
  let tf=15,state,view,book,stored,chart,choice='',busy=false;
  function load(){
    stored=localStorage.getItem(slot);
    book=stored===null?{format:Blind.fmt,ops:[]}:JSON.parse(stored);
    state=engine.restore(book);
  }
  function save(next,s){
    if(stored!==localStorage.getItem(slot))throw Error('Журнал изменился в другой вкладке. Перезагрузите страницу.');
    const v=JSON.stringify(next);
    localStorage.setItem(slot,v);
    if(localStorage.getItem(slot)!==v)throw Error('Браузер не подтвердил запись.');
    stored=v;state=s;book=next;
  }
  function record(op){
    const s=engine.advance(state,op);
    save({format:book.format,ops:book.ops.concat(op)},s);
  }
  function fail(e){return e.name==='SecurityError'||e.name==='QuotaExceededError'?'Хранилище недоступно. Разрешите локальное сохранение или освободите место.':e.name==='SyntaxError'?'Файл повреждён.':e.message}
  function metric(k,v){put(k,signed(v));$(k).className=v>0?'up':v<0?'down':''}
  function quote(r){
    const a=r||view.bars[view.bars.length-1];
    put('OHLC',clock(a.t+tf*60000)+'   ·   O '+px(a.o)+'   H '+px(a.h)+'   L '+px(a.l)+'   C '+px(a.c));
  }
  function plot(){
    view=engine.frame(state,tf);
    const v=view;
    for(const n of [15,60,240])$(n).classList.toggle('on',tf===n);
    const lines=[],points=[];
    const add=(prices,color)=>prices.forEach(price=>lines.push({price,color}));
    add(v.zone,'#a08bef');add([v.level],'#e7b85c');if(v.local)add(v.local,'#43cdb2');
    const dot=(t,text,color)=>{
      const at=t-tf*60000;
      if(t&&v.bars.some(r=>r.t===at))points.push({time:at/1000,text,color,shape:'circle',position:v.side>0?'belowBar':'aboveBar',size:0.6});
    };
    dot(v.point,'Свип','#b19bff');dot(v.confirmedAt,'CHoCH','#5de0c3');
    chart.setData(v.bars,tf+'m',3);chart.study(lines,points);quote(null);
    $('Local').hidden=!v.local;
    put('Lag',v.lag?'Последнее закрытие на '+v.lag+' мин раньше':'Только закрытые свечи');
  }
  function memo(root,text){
    const el=document.createElement('div');el.className='bMemo';el.textContent=text;$(root).append(el);
  }
  const num=n=>String(n).replace('.',',');
  function settlement(r){
    if(!r)return '';
    const names={entry:'Вход',half:'Выход 50%',stop:'Стоп',target:'Цель',time:'Выход через 4ч',gap:'Открытие за стопом',order:'Спорный порядок касаний'};
    const status={open:'Позиция открыта. Продолжение в журнале.',miss:'Входа до завершения A1 не было.',unclear:'Порядок неизвестен. Итог не начислен.',missing:'Нет минутных данных.',waiting:'Ожидание входа.'};
    const lines=r.events.map(e=>'+'+(e.kind==='time'?240:e.i)+' мин · '+names[e.kind]+(e.price?' '+num(e.price):''));
    const result=r.netR===null?status[r.state]:'Итог с расходами '+(r.netR>0?'+':'')+r.netR.toFixed(3).replace('.',',')+' R';
    const compare=Number.isFinite(r.fullR)?['При выходе целиком '+r.fullR.toFixed(3).replace('.',',')+' R']:[];
    return ['Модель M1 · от слома',...lines,result,...compare].join('\n');
  }
  function answer(a){
    const p=a.plan;
    return (a.stage==='sweep'?'Свип':'Слом')+' · '+labels[a.choice]+(a.known?' · знакомый':'')+'\n'+a.why+
      (p?'\nВход '+num(p.entry)+' · стоп '+num(p.stop)+' · цель '+num(p.target)+
        (p.fee===undefined?' · старый план без расчёта':(p.half===null?'':' · 50% по '+num(p.half))+' · расходы '+num(p.fee)+'% на сторону'):'');
  }
  function choose(next){
    choice=next;
    for(const k of ['Watch','Skip','Plan'])$(k).setAttribute('aria-pressed',String(k.toLowerCase()===choice));
    $('Prices').hidden=choice!=='plan';
    $('Cost').hidden=choice!=='plan';
    $('Lock').disabled=!choice;
    put('Error','');
  }
  function draw(){
    plot();
    const v=view,confirm=v.stage==='confirm';
    put('Id','Сценарий '+String(v.id).padStart(2,'0'));
    $('Bias').className=v.side>0?'up':'down';put('Bias',v.side>0?'Лонг':'Шорт');
    put('Price',px(v.close));put('VW',px(v.vwap));metric('Move',v.change);metric('BTC',v.btc);metric('Flow',v.delta);
    put('Time',clock(Blind.origin+v.elapsed*60000)+' от свипа');
    put('Tag',v.final?'Итог A1':v.needs?'Решение до раскрытия' : 'Ход сценария');
    put('Stage',v.final?v.result:confirm?'Слом структуры на H1':'Свип подтверждён');
    put('Explain',v.final?'Условие проверено на закрытии свечи. Итог формации и расчёт плана показаны отдельно.':
      confirm?'Час закрылся за уровнем слома. Ждём первый возврат к зоне M15. Реши, стоит ли следить за ретестом.':
      'Цена вернулась за экстремум к закрытию часа. Для слома нужен часовой бар с закрытием '+(v.side>0?'выше ':'ниже ')+px(v.level)+'.');
    $('Levels').replaceChildren();
    for(const [title,value] of [['Зона H4',band(v.zone)],['Экстремум',px(v.extreme)],['Уровень слома',px(v.level)],['Зона M15',v.local&&band(v.local)]]){
      if(!value)continue;
      const line=document.createElement('div'),label=document.createElement('span'),data=document.createElement('b');
      label.textContent=title;data.textContent=value;line.append(label,data);$('Levels').append(line);
    }
    $('Past').replaceChildren();v.answers.forEach(a=>memo('Past',answer(a)));
    if(v.execution)memo('Past',settlement(v.execution));
    $('Form').reset();choose('');$('Form').hidden=!v.needs;$('Run').hidden=v.needs;
    $('Plan').hidden=!confirm;
    if(confirm&&v.local)$('Entry').placeholder='Зона '+px(v.side>0?v.local[1]:v.local[0]);
    $('Know').checked=v.exposed||v.answers.some(a=>a.known);$('Know').disabled=$('Know').checked;
    $('Step').hidden=v.final;$('Next').hidden=v.finished;
    put('Next',v.final?'Дальше →':'К событию →');
    put('Done',v.finished?'Серия завершена. Скачай журнал, чтобы сохранить решения.':
      v.final?'Вопрос закрыт. Результат добавлен в журнал.':
      v.answers.some(a=>a.choice==='skip')?'Идея пропущена. Продолжение доступно только для просмотра.':
      v.other?'Открыта следующая свеча.':'Решение записано. Теперь можно открыть продолжение.');
    put('Hint',v.exposed?'После выхода в скринер следующие ответы отмечаются как знакомые.':
      v.needs?'Продолжение откроется после записи. Изменить ответ нельзя.':
      v.finished?'Журнал доступен по кнопке сверху.':'Шаг открывает до 15 минут. Если раньше потребуется другое решение, появится его сценарий.');
    $('Grid').scrollTop=0;$('Desk').scrollTop=0;
  }
  function enter(){
    document.body.classList.remove('bRegular');
    if(!dlg.open)dlg.showModal();
    try{
      load();
      if(!chart)chart=window.createChart($('Chart'),quote,clock);
      draw();
    }catch(e){
      put('Error',fail(e));$('Form').hidden=true;$('Run').hidden=true;
    }
  }
  $('Open').onclick=enter;
  function leave(){
    if(!confirm('Обычный скринер может раскрыть исходы. Следующие решения будут помечены как знакомые. Выйти?'))return;
    try{
      if(state&&!state.exposed)record({type:'exposed'});
      dlg.close();document.body.classList.add('bRegular');
    }catch(e){put('Error',fail(e))}
  }
  $('Exit').onclick=leave;dlg.oncancel=e=>e.preventDefault();
  for(const k of ['Watch','Skip','Plan'])$(k).onclick=()=>choose(k.toLowerCase());
  for(const n of [15,60,240])$(n).onclick=()=>{if(state){tf=n;plot()}};
  function commit(op){
    if(busy||!state)return;
    try{record(op);draw()}catch(e){put('Error',fail(e))}
  }
  $('Form').onsubmit=e=>{
    e.preventDefault();if(!view?.needs||!choice)return;
    const val=k=>Number($(k).value.trim().replace(',','.'));
    const plan=choice==='plan'?{entry:val('Entry'),stop:val('Stop'),target:val('Target'),
      half:$('Half').value.trim()?val('Half'):null,fee:$('Fee').value.trim()?val('Fee'):NaN}:null;
    commit({type:'answer',stage:view.stage,id:view.id,choice,plan,why:$('Reason').value,known:$('Know').checked,tf,at:Date.now()});
  };
  $('Next').onclick=()=>commit({type:'next'});$('Step').onclick=()=>commit({type:'step'});
  function log(){
    $('List').replaceChildren();
    if(!view)return;
    if(!view.history.length&&!view.answers.length)memo('List','Пока нет записей. Здесь появятся твои ответы и уже открытые исходы.');
    const extra=r=>r?'\n'+settlement(r):'';
    if(view.finished)memo('List','Серия завершена. По всем планам показано полное окно в 4 часа от слома.');
    const outcomes=[...view.history,view].map(r=>r.execution).filter(Boolean);
    if(outcomes.length){
      const count=k=>outcomes.filter(r=>r.state===k).length;
      memo('List','Планы после итога A1 · '+outcomes.length+'\nЗакрыто '+count('done')+' · открыто '+count('open')+' · без входа '+count('miss')+'\nСпорных '+count('unclear')+' · без данных '+count('missing'));
    }
    if(view.answers.length)memo('List','Сценарий '+view.id+(view.final?' · '+view.result:'')+'\n'+view.answers.map(answer).join('\n')+extra(view.execution));
    for(const row of view.history.slice().reverse())memo('List','Сценарий '+row.id+' · '+row.result+'\n'+row.answers.map(answer).join('\n')+extra(row.execution));
    const shown=new Set([...view.history.map(r=>r.id),view.id]);
    const active=new Set(state.answers.map(r=>r.id).filter(id=>!shown.has(id)));
    for(const id of active)memo('List','Сценарий '+id+' · продолжается\n'+state.answers.filter(a=>a.id===id).map(answer).join('\n'));
  }
  function openSheet(guide){
    put('Title',guide?'Как проходит разбор':'Журнал решений');
    $('Guide').hidden=!guide;$('Book').hidden=guide;
    if(!guide){log();put('Notice','В копию входят ответы и текущий шаг. Она не содержит будущих исходов.')}
    sheet.showModal();sheet.scrollTop=0;
  }
  $('Help').onclick=()=>openSheet(true);$('Log').onclick=()=>openSheet(false);
  $('Close').onclick=()=>sheet.close();
  $('Save').onclick=async()=>{
    try{
      if(!state||localStorage.getItem(slot)!==stored)throw Error('Обновите страницу перед выгрузкой.');
      const payload=book,hash=await Cards.digest(payload);
      const a=document.createElement('a');
      a.href=URL.createObjectURL(new Blob([JSON.stringify({payload,hash})],{type:'application/json'}));
      a.download='A1-blind-'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
      put('Notice','Проверь файл в загрузках. Черновики в копию не входят.');
    }catch(e){put('Notice',fail(e))}
  };
  $('Import').onclick=()=>{$('File').value='';$('File').click()};
  $('File').onchange=async()=>{
    const file=$('File').files[0];if(!file||busy||!state)return;
    busy=true;
    try{
      if(file.size>2000000)throw Error('Файл больше 2 МБ.');
      const {payload,hash}=JSON.parse(await file.text());
      if(!payload||hash!==await Cards.digest(payload))throw Error('Повреждён файл слепого режима.');
      if(payload.format==='hq.blind.1')payload.format=Blind.fmt;
      const next=engine.extend(book,payload);
      if(payload.ops.length===book.ops.length){put('Notice','Эта копия уже открыта.');return}
      if(!confirm('Продолжить с более позднего шага из копии? Незавершённый черновик будет сброшен.'))return;
      save(payload,next);draw();log();put('Notice','Журнал и текущий шаг восстановлены.');
    }catch(e){put('Notice',fail(e))}
    finally{busy=false}
  };
  enter();
}
