'use strict';
(()=>{
  const $=s=>document.getElementById('pl'+s);
  const M=60000,desk=document.getElementById('planDesk'),sample=/*PLAN_SAMPLE*/[];
  const sources=new Map(Object.entries(historyData).map(([s,h])=>[s,h['1m']]));
  if(sample.length)sources.set('STRKUSDT',sample);
  const example={side:1,trigger:.05468,low:.05460,high:.05468,stop:.05419,t1:.05505,t2:.05555,fee:.1,ttl:30};
  const keys=Object.keys(example), field=k=>$(k[0].toUpperCase()+k.slice(1));
  const stamp=t=>Workspace.stamp(t).slice(11);
  const num=x=>x.toLocaleString('ru-RU',{useGrouping:false,maximumFractionDigits:8});
  const money=x=>x.toFixed(2).replace('.',',')+'R';
  const tag={wait:'Ждём закрытия M5',return:'Ждём ретеста',touch:'Касание зоны',miss:'Движение упущено',expired:'Срок истёк',gap:'Разрыв данных',cancel:'План отменён',unclear:'Порядок неизвестен',jump:'Зона пропущена',end:'Конец архива',confirmed:'Пробой подтверждён',close:'Закрытие M5',draft:'Новый план'};
  let locked=false,coin='',start=0,step=0,p=null,bars=[],result=null;
  let origin=null,watchId=null,live=false,liveBars=[],busy=false,control,scope='',requestId=0;
  // A checkpoint is written synchronously on each field change and each archive step.
  // No unload hook or timer is required. A saved draft is never activated by restoration.
  const draftPrefix=Workspace.prefs+':resume2:';
  const draftBox=document.getElementById('wDrafts');
  const values=()=>keys.map(k=>field(k).value);
  function checkpoint(){
    if(!coin||!start||live&&locked||busy&&!live)return;
    const name=draftPrefix+(live?'m':'a')+'-'+coin+(origin?'-'+origin.T+'-'+p.side:'');
    const tail=live?liveBars.slice(-50):[];
    const state={coin,live,start,locked,raw:values(),step,time:Date.now(),
      pre:live?tail.filter((r,i)=>r[0]===start-(tail.length-i)*M):null,event:origin?.id||null};
    try{
      const raw=JSON.stringify(state);
      localStorage.setItem(name,raw);
      if(localStorage.getItem(name)!==raw)throw Error();
      $('DraftNote').textContent='Сохранено · '+Workspace.stamp(state.time,true).slice(11)+' · открыть через «Планы»';
    }catch{$('DraftNote').textContent='Не удалось сохранить черновик. Данные пока только в окне.'}
  }
  function restore(d){
    const must=x=>{if(!x)throw Error()};
    must(typeof d.live==='boolean'&&typeof d.locked==='boolean'&&Workspace.validSymbol(d.coin));
    must(Array.isArray(d.raw)&&d.raw.length===keys.length&&d.raw.every(v=>typeof v==='string'&&v.length<256));
    must(['1','-1'].includes(d.raw[0])&&Number.isSafeInteger(d.start)&&d.start>0&&d.start%M===0);
    must(Number.isInteger(d.step)&&d.step>=0&&d.step<=360&&(!d.step||d.locked));
    let src=null,plan=null;
    if(d.live){
      must(!d.locked&&!d.event&&d.start<4102444800000&&Array.isArray(d.pre)&&d.pre.length>=1&&d.pre.length<=50);
      d.pre.forEach((r,i)=>{
        must(Array.isArray(r)&&r.length===6&&r.every(Number.isFinite));
        must(r[0]===d.start-(d.pre.length-i)*M&&r[3]>0&&r[3]<=Math.min(r[1],r[4])&&r[2]>=Math.max(r[1],r[4])&&r[5]>=0);
      });
    }else{
      const a=sources.get(d.coin),idx=a.findIndex(b=>b[0]===d.start);
      must(idx>0&&idx+d.step<=a.length);
      if(d.event){
        must(d.locked&&d.event===d.coin+(d.start-5*M));
        src=Scenario.make({symbol:d.coin,detectedAt:d.start,id:d.event},false);
      }
      if(d.coin==='STRKUSDT')must(d.start===1798020000000);
      if(d.locked){
        plan=PlanEngine.validate({start:d.start,...Object.fromEntries(keys.map((k,i)=>[k,Number(d.raw[i].replace(',','.'))]))});
        if(src)must(Object.entries(Scenario.choose(src,plan.side,d.start)).every(([k,v])=>plan[k]===v));
        const out=PlanEngine.evaluate(plan,a.slice(idx,idx+d.step),d.start+d.step*M);
        must(d.step<=plan.ttl&&(['wait','return','expired'].includes(out.state)||out.time+M===d.start+d.step*M));
      }
    }
    remember();scope='resume-'+d.time;watchId=null;origin=src;
    ({live,coin,start,step,locked}=d);liveBars=d.pre||[];p=plan;
    document.getElementById('wDesk').close();desk.showModal();coinList();dates();
    keys.forEach((k,i)=>field(k).value=d.raw[i]);
    if(!locked){try{p=read()}catch{p=null}}
    render();$('DraftNote').textContent='Восстановлено · '+Workspace.stamp(d.time,true)+(live?' · обнови снимок перед проверкой':'');
  }
  function drafts(){
    draftBox.replaceChildren();
    try{
      const all=Object.keys(localStorage).filter(k=>k.startsWith(draftPrefix));
      let broken=0;
      const items=[];
      for(const name of all){
        try{
          const d=JSON.parse(localStorage.getItem(name));
          if(!Workspace.validSymbol(d.coin)||!Number.isSafeInteger(d.time)||d.time<0||d.time>4102444800000)throw Error();
          items.push(d);
        }catch{broken++}
      }
      if(!items.length&&!broken)return;
      const group=document.createElement('details'),summary=document.createElement('summary');
      summary.textContent='Продолжить разбор или черновик · '+items.length+(broken?' · повреждено '+broken:'');
      group.append(summary);draftBox.append(group);
      for(const d of items.sort((a,b)=>b.time-a.time)){
        const btn=document.createElement('button');
        btn.textContent=d.coin+' · '+(d.raw?.[0]==='-1'?'Шорт':'Лонг')+' · '+(d.live?'Рынок · черновик':'Архив · '+(d.locked?'шаг '+d.step:'черновик'))+' · '+Workspace.stamp(d.time,true);
        btn.onclick=()=>{try{restore(d)}catch{btn.textContent='Копия не читается. Оригинал сохранён.'}};
        group.append(btn);
      }
    }catch{draftBox.textContent='Черновики недоступны.'}
  }
  window.addEventListener('draft-list',drafts);
  const sessions=new Map();
  const data=()=>live?liveBars:sources.get(coin);
  const pick=(v,t)=>new Option(t,v);
  function coinList(){
    $('Coin').replaceChildren();
    for(const s of live?[coin]:sources.keys())$('Coin').add(pick(s,s.replace('USDT','')+' / USDT'+(s==='STRKUSDT'&&!live?' · пример':'')));
    $('Coin').value=coin;
    $('Badge').textContent=live?'Рынок · без ордеров':'Архив · без ордеров';
  }
  function dates(){
    const all=data();$('Time').replaceChildren();
    const times=live||origin?[start]:coin==='STRKUSDT'?[1798020000000]:all.slice(50,-5).filter(b=>b[0]%900000===0).map(b=>b[0]);

    if(!live&&coin!=='STRKUSDT'&&start>=all[0][0]+M&&start<=all.at(-1)[0]&&!times.includes(start))times.push(start);
    times.sort((a,b)=>a-b);
    if(!times.includes(start))start=times[Math.max(0,times.length-5)];
    for(const t of times)$('Time').add(pick(t,Workspace.stamp(t).slice(0,16)));
    $('Time').value=String(start);
    $('Zone').textContent=Workspace.zone();
  }
  function fill(plan){
    for(const k of keys)field(k).value=String(plan[k]).replace('.',',');
  }
  function read(){
    const values={start};
    for(const k of keys){
      const raw=field(k).value.trim().replace(',','.');
      values[k]=/^-?(?:\d+\.?\d*|\.\d+)$/.test(raw)?Number(raw):NaN;
    }
    return PlanEngine.validate(values);
  }
  function prices(){
    if(!live&&coin==='STRKUSDT')return example;
    const x=data().find(b=>b[0]===start-M)[4];
    const price=k=>+((x*k).toPrecision(6));
    return {side:1,low:price(1.001),high:price(1.002),trigger:price(1.002),stop:price(.996),t1:price(1.008),t2:price(1.014),fee:.10,ttl:30};
  }
  function select(s,t=0){
    origin=null;coin=s;start=t;step=0;coinList();dates();fill(prices());
    locked=s==='STRKUSDT';p=read();render();
  }
  function draw(){
    const box=$('Graph'),w=box.clientWidth,h=box.clientHeight;
    if(!w||!bars.length){box.replaceChildren();return}
    const N=w<480?25:46,series=bars.slice(-N);
    let min=Math.min(...series.map(r=>r[3])),max=Math.max(...series.map(r=>r[2]));
    const last=series.at(-1)[4],spread=Math.max(max-min,last*.001);
    if(p){for(const v of [p.stop,p.high,p.low,p.trigger,p.t1,p.t2])if(Math.abs(v-last)<3*spread){min=Math.min(v,min);max=Math.max(v,max)}}
    min-=spread*.1;max+=spread*.1;
    const right=w-86,bottom=h-58,dx=right/series.length,x=i=>dx*(i+.5),y=v=>7+(max-v)/(max-min)*(bottom-7);
    const peak=Math.max(...series.map(b=>b[5]),1),els=[];
    const line=(u,v,a,b,c,d='')=>els.push('<line x1="'+u+'" y1="'+v+'" x2="'+a+'" y2="'+b+'" stroke="'+c+'" stroke-width="1" stroke-dasharray="'+d+'"/>');
    const txt=(a,b,s,c='#9ba5bb',align='start')=>els.push('<text fill="'+c+'" x="'+a+'" y="'+b+'" text-anchor="'+align+'" font-size="11">'+s+'</text>');
    const rect=(a,b,r,q,c)=>els.push('<rect x="'+a+'" y="'+b+'" width="'+r+'" height="'+q+'" fill="'+c+'"/>');
    for(let j=0;j<=5;j++)line(0,7+(bottom-7)*j/5,right,7+(bottom-7)*j/5,'#202637');
    if(p&&p.low>=min&&p.high<=max)rect(0,y(p.high),right,Math.max(1,y(p.low)-y(p.high)),'#9982fe30');
    series.forEach(([t,o,hi,lo,c,v],i)=>{
      const a=x(i),color=c>=o?'#21c89c':'#fa607e',size=Math.max(1,dx*.64);
      if(t===start){line(a-dx/2,0,a-dx/2,h-20,'#8e7dd9','3 4');
        if(i&&series[i-1][0]+M<t)txt(a-7,14,'Пауза до старта','#b8adff','end');
      }
      if(t%(w<480?10*M:15*M)===0&&a>16&&a<right-16)txt(a,h-3,stamp(t),'#909ab0','middle');
      line(a,y(hi),a,y(lo),color);
      rect(a-size/2,y(Math.max(o,c)),size,Math.max(1,Math.abs(y(o)-y(c))),color);
      rect(a-size/2,h-20-32*v/peak,size,32*v/peak,color+'88');
    });
    const markers=[[last,'Цена','#e7ecfb']];
    if(p)markers.push([p.trigger,'M5','#b8adff'],[p.stop,'Отм','#ff869b'],[p.t1,'Ц1','#46d4b2'],[p.t2,'Ц2','#46d4b2']);
    let keyY=-16;
    for(const [v,k,c] of markers.filter(a=>a[0]>=min&&a[0]<=max).sort((a,b)=>b[0]-a[0])){
      line(0,y(v),right,y(v),c,'4 5');
      const next=Math.max(y(v)+3,keyY+14);
      line(right,y(v),right+5,next-3,c);txt(right+6,next,k+' '+num(v),c);keyY=next;
    }
    box.innerHTML='<svg viewBox="0 0 '+w+' '+h+'" aria-hidden="true">'+els.join('')+'</svg>';
  }
  function render(){
    const asOf=start+step*M;
    const recent=data().filter(b=>b[0]>=start&&b[0]+M<=asOf);
    bars=data().filter(b=>b[0]+M<=asOf);
    const v=bars.at(-1),editable=!locked,btn=$('Lock');
    const proposal=!live&&coin==='STRKUSDT'&&keys.every(k=>p&&p[k]===example[k]);
    $('DraftNote').textContent='';$('Err').textContent='';
    for(const k of keys)field(k).disabled=locked;
    $('Time').disabled=live||coin==='STRKUSDT'||(locked&&step>0);
    $('Coin').disabled=live||(locked&&step>0);
    $('Origin').hidden=!origin;
    $('List').hidden=!live;
    $('Check').hidden=!live;
    $('Load').hidden=live;
    for(const a of ['One','Five','Finish','Reset'])$(a).hidden=live;
    btn.hidden=locked;
    $('Edit').hidden=!locked;
    $('Mode').textContent=proposal?'Пример STRK':locked?'Зафиксировано':'Черновик';
    $('Export').disabled=editable;
    result=p&&locked?PlanEngine.evaluate(p,recent,asOf):{state:'draft',events:[]};
    FlowUI.show('flowConfirm',origin,result.confirmed,recent.find(b=>b[0]===result.confirmed-M),'При подтверждении');
    const canStep=()=>['wait','return'].includes(result.state);
    if(!live&&canStep()&&asOf>=data().at(-1)[0]+M)result.state='end';
    for(const a of ['Five','One','Finish'])$(a).disabled=!canStep();
    $('Reset').disabled=!step;
    $('Check').disabled=locked&&(!canStep()||!!Watch.get(watchId)?.alt||!!Watch.get(watchId)?.paused);
    $('Check').textContent=locked?'Проверить минуты':'Обновить снимок';
    $('Info').textContent=live?(locked?'Старт '+Workspace.stamp(start)+' · '+Watch.status(Watch.get(watchId)):'Закрытые M1 · введи свои уровни. После фиксации план появится в списке.'):'';
    $('Info').hidden=!live;
    $('Edit').textContent=live?'Новый план':'Свой план';
    $('Export').textContent=live?'Скачать отчёт JSON':'Скачать JSON';
    $('State').textContent=tag[result.state];
    $('State').parentNode.dataset.state=result.state;
    const why={
      draft:live?'Введи уровни и зафиксируй план. Никакие сделки не отправляются.':'Проверь уровни и зафиксируй их до открытия следующих минут. Значения для примера можно изменить.',
      wait:p?'Закрытие M5 строго '+(p.side===1?'выше ':'ниже ')+num(p.trigger)+'. Выход '+(p.side===1?'ниже ':'выше ')+num(p.stop)+' отменяет план.':'',
      return:p?'Теперь ждём возврата к '+num(p.low)+' – '+num(p.high)+' со следующей минуты.':'',
      touch:'После подтверждения цена коснулась зоны. Исполнение сделки не проверено.',
      cancel:'Цена вышла за границу отмены. Вход не засчитан. Результат сделки — прочерк.',
      jump:'Минута открылась за зоной. Исполнение не предполагаем.',
      miss:'Первая цель достигнута до проверенного ретеста. Входа нет.',
      unclear:'Внутри минуты несколько событий. По OHLC последовательность неизвестна.',
      gap:'Минута отсутствует, повторена или некорректна. Проверка остановлена.',
      expired:'Время ожидания закончилось. Новый план проверяется отдельно.',
      end:'Доступные свечи закончились. Исход не установлен.'
    };
    $('Reason').textContent=why[result.state];
    if(Watch.get(watchId)?.blocked){
      $('Reason').textContent='Цель или отмена задеты между событием и стартом. Входа нет.';
      $('State').textContent='Сценарий снят до старта';$('Check').disabled=true;
    }
    if(origin){$('Edit').hidden=true;$('Time').disabled=true;$('Coin').disabled=true;$('Load').hidden=true}
    $('Price').innerHTML='<b>'+num(v[4])+'</b><span>М1 · до '+(live?Workspace.stamp(v[0]+M):stamp(v[0]+M))+'</span><span>Мин. '+num(v[3])+'　Макс. '+num(v[2])+'</span>';
    $('History').replaceChildren();
    const events=[{state:'start',time:start},...result.events];
    for(const e of events.reverse()){
      const line=document.createElement('div');line.className='pl-event';
      const day=Workspace.stamp(e.time).slice(0,10)!==Workspace.stamp(start).slice(0,10);
      line.innerHTML='<span>'+(day?Workspace.stamp(e.time).slice(5):stamp(e.time))+'</span><b>'+(tag[e.state]||'Начало проверки')+'</b><span>'+(e.price!=null?num(e.price):'—')+'</span>';
      $('History').append(line);
    }
    $('History').scrollTop=0;
    $('Risk').innerHTML=!p?'—':'<div class="pl-r"><span>Вход</span><span>Цель 1</span><span>Цель 2</span></div>'+
      [...new Set([p.low,p.high])].map(v=>'<div class="pl-r"><span>'+num(v)+'</span>'+[p.t1,p.t2].map(t=>'<b>'+money(PlanEngine.ratio(p,v,t))+'</b>').join('')+'</div>').join('');
    draw();
    if(!live&&locked&&(step||origin||coin!=='STRKUSDT'))checkpoint();
  }
  function advance(n){
    const target=step+n;
    while(step<target&&start+step*M<data().at(-1)[0]+M){
      step++;
      const to=start+step*M;
      const r=PlanEngine.evaluate(p,data().filter(b=>b[0]>=start&&b[0]<to),to);
      if(!['wait','return'].includes(r.state)||(r.confirmed===to))break;
    }
    render();
  }
  function remember(){
    if(scope&&coin&&bars.length&&scope.split('-')[1]===coin)
      sessions.set(scope,{coin,start,step,locked,p,liveBars,watchId,raw:keys.map(k=>field(k).value)});
  }
  function updateWatch(){
    const r=Watch.get(watchId);
    if(!r||!live||!locked)return;
    origin=r.source||null;coin=r.coin;p=r.p;start=p.start;step=r.rows.length;liveBars=r.pre.concat(r.rows);
    coinList();dates();fill(p);render();
  }
  window.addEventListener('watch-sync',()=>{if(desk.open&&!busy)updateWatch()});
  window.addEventListener('watch-open',e=>{
    if(!Watch.get(e.detail))return;
    remember();scope='watch-'+e.detail;watchId=e.detail;locked=true;live=true;
    desk.showModal();updateWatch();
  });
  $('Origin').onclick=()=>{if(origin)window.dispatchEvent(new CustomEvent('scenario',{detail:{src:origin,editable:false}}))};
  window.addEventListener('archive-scenario',e=>{
    remember();
    const {src,side}=e.detail;
    scope='scenario-'+src.id;watchId=null;origin=src;live=false;locked=true;
    coin=src.coin;start=src.T;step=0;p=Scenario.choose(src,side,start);
    desk.showModal();coinList();dates();fill(p);render();
  });
  $('List').onclick=()=>{desk.close();Watch.open()};
  $('Open').onclick=()=>{
    desk.showModal();
    const ctx=window.planContext(),key=ctx.mode+'-'+ctx.symbol+'-'+ctx.cutoff;
    if(scope!==key){
      remember();watchId=null;origin=null;
      scope=key;live=ctx.mode==='market';coin=ctx.symbol;
      if(sessions.has(key)){
        const saved=sessions.get(key);
        ({coin,start,step,locked,p,liveBars,watchId}=saved);if(watchId)return updateWatch();
        coinList();dates();keys.forEach((k,i)=>field(k).value=saved.raw[i]);render();
      }else if(live){
        coinList();step=0;start=0;locked=false;p=null;liveBars=[];bars=[];
        for(const k of keys)field(k).value=['side','fee','ttl'].includes(k)?String(example[k]):'';
        refresh('new');
      }else select(coin,ctx.cutoff);
    }else if(watchId)updateWatch();
    else if(!live&&coin!==ctx.symbol)select(ctx.symbol,ctx.cutoff);
    else if(live&&!liveBars.length)refresh('new');
    else {dates();render()}
  };
  $('Close').onclick=()=>desk.close();
  desk.addEventListener('close',()=>{requestId++;control?.abort();setBusy(false)});
  function setBusy(on){
    busy=on;
    for(const block of desk.querySelectorAll('.pl-left,.pl-side'))block.inert=on;
    desk.classList.toggle('pl-busy',on);
  }
  async function refresh(action){
    if(busy)return;
    const id=++requestId,ctx=window.planContext(),ctrl=new AbortController();
    control=ctrl;
    const timer=setTimeout(()=>ctrl.abort(),14500);
    setBusy(true);
    $('Info').hidden=false;
    $('Info').textContent='Запрос закрытых минут '+coin+'…';
    if(!liveBars.length){
      $('Coin').disabled=true;$('Time').disabled=true;
      $('Time').replaceChildren();$('Zone').textContent=Workspace.zone();
      $('State').textContent='Получаем данные';$('Reason').textContent='';
      $('Origin').hidden=true;FlowUI.show('flowConfirm',null);
      for(const k of ['History','Price','Graph','Risk','Err','Mode','DraftNote'])$(k).replaceChildren();
      for(const k of ['One','Five','Finish','Reset','Edit','Load','Lock'])$(k).hidden=true;
      $('Export').disabled=true;
    }
    try{
      if(locked){
        if(!watchId)throw Error('Открой сохранённый план из списка.');
        await Watch.run(watchId);
        if(requestId===id)updateWatch();
        return;
      }
      const now=await ctx.clock(ctrl.signal);
      const end=Math.floor((now-SETTLE_MS)/M)*M;
      const draft=action==='lock'?read():null;
      const boundary=draft?(Math.floor(now/M)+1)*M:end;
      const next=await ctx.candles(coin,end-50*M,end,ctrl.signal);
      if(id!==requestId)return;
      if(!draft&&liveBars.length&&next.at(-1)[0]<liveBars.at(-1)[0])throw Error('Биржа вернула более старый снимок');
      if(draft){
        const savedId=await Watch.capture(coin,{...draft,start:boundary},next,ctrl.signal);
        if(id!==requestId)return;
        watchId=savedId;locked=true;updateWatch();
      }else{
        liveBars=next;start=boundary;step=0;
        try{p=read()}catch{p=null}
        dates();render();
      }
    }catch(e){
      if(id!==requestId)return;
      if(!liveBars.length){
        $('State').textContent='Нет снимка';$('Check').hidden=false;$('Check').disabled=false;$('Check').textContent='Повторить';
        for(const k of keys)field(k).disabled=true;
      }
      $('Info').textContent='Сверка не выполнена. '+(ctrl.signal.aborted?'Истекло время запроса.':e.message);
    }finally{clearTimeout(timer);if(id===requestId)setBusy(false)}
  }
  $('Check').onclick=()=>refresh('check');
  $('Coin').onchange=()=>select($('Coin').value);
  $('Time').onchange=()=>{start=Number($('Time').value);step=0;locked=false;fill(prices());p=read();render()};
  $('One').onclick=()=>advance(1);$('Five').onclick=()=>advance(5);$('Finish').onclick=()=>advance(360);
  $('Reset').onclick=()=>{step=0;render();checkpoint()};
  $('Edit').onclick=()=>{
    const last=data().at(-1);
    if(live&&last){watchId=null;start=last[0]+M;liveBars=liveBars.slice(-50);dates()}
    step=0;locked=false;p=read();render();checkpoint();$('Side').focus()
  };
  $('Form').oninput=()=>{
    if(locked)return;
    try{p=read();render()}catch(e){p=null;render();$('Err').textContent=e.message}
    checkpoint();
  };
  $('Form').onsubmit=e=>{
    e.preventDefault();if(locked)return;
    if(live){try{read();refresh('lock')}catch(x){$('Err').textContent=x.message}return}
    try{p=read();locked=true;step=0;render();checkpoint();$('One').focus()}catch(x){$('Err').textContent=x.message}
  };
  $('Export').onclick=()=>{
    if(!locked)return;
    const record=Watch.get(watchId);
    const raw=JSON.stringify({format:live?'enot-report-1':'enot-plan-1',coin,plan:p,step,
      result:record?.blocked?{state:'blocked',events:[]}:result,origin,blocked:!!record?.blocked,
      before:record?.before},null,2);
    const a=document.createElement('a');a.download='Enot_'+coin+'_'+start+'_'+step+'.json';
    a.href=URL.createObjectURL(new Blob([raw],{type:'application/json'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  $('Load').onclick=()=>$('File').click();
  $('File').onchange=async()=>{
    if(live)return;
    const request=++requestId;
    const file=$('File').files[0];$('File').value='';if(!file)return;
    try{
      if(file.size>100000)throw Error();
      const obj=JSON.parse(await file.text());
      if(requestId!==request||live)return;
      if(obj.format!=='enot-plan-1'||!sources.has(obj.coin)||!Number.isInteger(obj.step)||obj.step<0||obj.step>360)throw Error();
      const next=PlanEngine.validate(Object.fromEntries(['start',...keys].map(k=>[k,obj.plan[k]])));
      const src=sources.get(obj.coin),idx=src.findIndex(b=>b[0]===next.start);
      if(obj.coin==='STRKUSDT'?next.start!==1798020000000:idx<1||idx>=src.length)throw Error();
      if(idx+obj.step>src.length||obj.step>next.ttl)throw Error();
      const run=PlanEngine.evaluate(next,src.slice(idx,idx+obj.step),next.start+obj.step*M);
      if(!['wait','return','expired'].includes(run.state)&&run.time+M!==next.start+obj.step*M)throw Error();
      if(obj.origin){
        const a=obj.origin;
        const expected=Scenario.make({symbol:obj.coin,detectedAt:next.start,id:obj.coin+(next.start-300000)},false);
        if(JSON.stringify(a)!==JSON.stringify(expected)||Object.entries(Scenario.choose(expected,next.side,next.start)).some(([k,v])=>next[k]!==v))throw Error();
        scope='scenario-'+a.id;origin=expected;
      }
      coin=obj.coin;start=next.start;step=obj.step;p=next;locked=true;$('Coin').value=coin;dates();fill(p);render();
    } catch {$('Err').textContent='Не удалось открыть план. Нужен JSON из этой версии архива.'}
  };
  new ResizeObserver(draw).observe($('Graph'));
})();
