'use strict';
function mountFlow(archive){
  const $=key=>document.getElementById('f'+key),put=(k,v)=>$(k).textContent=v;
  const fmt=(v,n=2)=>Number.isFinite(v)?v.toLocaleString('ru-RU',{minimumFractionDigits:n,maximumFractionDigits:n}):'—';
  const signed=(v,n=2)=>(v>0?'+':'')+fmt(v,n);
  function compact(v){
    if(!Number.isFinite(v))return '—';
    return Math.abs(v)>=1e9?fmt(v/1e9,2)+'B':Math.abs(v)>=1e6?fmt(v/1e6,2)+'M':Math.abs(v)>=1e4?fmt(v/1e3,1)+'K':fmt(v,2);
  }
  const clock=(t,places=8)=>new Date(t).toISOString().slice(11,11+places);
  const priceDigits={ETHUSDT:2,BTCUSDT:1,DOGEUSDT:5,XRPUSDT:4,SOLUSDT:3,LINKUSDT:3};
  let feed=null,refresh=null,span=15,large=false,lastView=null,chart,price,volume,oi,hover,reset=true,active=false,linked=null;
  const lab=$('Lab');
  function quote(){
    if(!lastView)return;
    const v=lastView,bar=hover?v.bars.find(b=>b.t===hover):v.bars.at(-1),digits=priceDigits[v.symbol];
    const point=hover?v.oi.filter(o=>(o.received==null?o.t:o.received+(v.exchangeNow-v.time))<=hover+(v.mode==='live'?999:59999)).at(-1):v.last;
    put('Ohlc',(bar?clock(bar.t,v.mode==='live'?8:5):'Цена')+(bar?'  O '+fmt(bar.o,digits)+'  H '+fmt(bar.h,digits)+'  L '+fmt(bar.l,digits)+'  C '+fmt(bar.c,digits):''));
    put('BarDelta','Дельта · '+(feed?'1с':'1м')+(bar?'   '+compact(bar.d)+' USDT':''));
    put('BarOI','Открытый интерес'+(point?' · '+clock(point.t)+'   '+fmt(point.v,3):''));
  }
  function initChart(){
    const L=window.LightweightCharts;
    chart=L.createChart($('Chart'),{
      autoSize:true,layout:{background:{type:L.ColorType.Solid,color:'#0d1019'},textColor:'#9da8bf',fontSize:11,
        panes:{separatorColor:'#32394b',enableResize:false}},
      grid:{vertLines:{color:'#1b2030'},horzLines:{color:'#1b2030'}},
      crosshair:{mode:L.CrosshairMode.Normal},rightPriceScale:{borderColor:'#282f41'},
      localization:{locale:'ru-RU',timeFormatter:t=>clock(t*1000)},
      timeScale:{timeVisible:true,borderColor:'#293042',tickMarkFormatter:t=>clock(t*1000,feed?8:5),rightOffset:3}});
    price=chart.addSeries(L.CandlestickSeries,{upColor:'#25c795',downColor:'#ed5674',wickUpColor:'#25c795',wickDownColor:'#ed5674',borderVisible:false,priceLineWidth:1},0);
    volume=chart.addSeries(L.HistogramSeries,{priceFormat:{type:'volume'},priceLineVisible:false,lastValueVisible:false},1);
    oi=chart.addSeries(L.AreaSeries,{lineColor:'#ad92ff',lineWidth:2,topColor:'#8c64ee59',bottomColor:'#8c64ee04',
      priceLineVisible:false,pointMarkersVisible:true,pointMarkersRadius:2,priceFormat:{type:'price',precision:3,minMove:.001}},2);
    [51,23,26].forEach((weight,i)=>chart.panes()[i].setStretchFactor(weight));
    for(const series of [price,volume,oi])series.priceScale().applyOptions({scaleMargins:{top:.22,bottom:.1}});
    chart.subscribeCrosshairMove(e=>{hover=e.time?e.time*1000:null;quote()});
    $('Chart').ondblclick=()=>{reset=true;plot(lastView)};
  }
  function plot(v){
    if(!chart)initChart();
    const digits=priceDigits[v.symbol],ts=chart.timeScale();
    if(reset){
      price.applyOptions({priceFormat:{type:'price',precision:digits,minMove:10**(-digits)}});
      ts.applyOptions({secondsVisible:!!feed});
    }
    price.setData(v.bars.map(b=>({time:b.t/1000,open:b.o,high:b.h,low:b.l,close:b.c})));
    volume.setData(v.bars.map(b=>({time:b.t/1000,value:b.d,color:b.d>=0?'#24bc95cc':'#f05270d9'})));
    oi.setData(v.oi.map(o=>({time:Math.floor((o.received==null?o.t:o.received+(v.exchangeNow-v.time))/1000),value:o.v})));
    if(reset&&v.bars.length){
      const n=v.bars.length,limit=Math.max(38,Math.round($('Chart').clientWidth/8));
      ts.setVisibleLogicalRange({from:feed?n-90:Math.max(-2,n-limit),to:n+3});reset=false;
    }
    if(feed&&v.bars.length)ts.scrollToPosition(3,false);
    $('Wait').hidden=!!v.bars.length;quote();
  }
  function tint(k,v){
    $(k).className=v==null||v===0?'':v>0?'fBuy':'fSell';
  }
  function tape(v){
    const list=large?v.large:v.prints;
    put('Caption',feed?(large?'Крупнейшие за сеанс':'Последние агрегаты'):(large?'Максимумы сторон за минуту · топ по обороту':'Последние за минуту с '+clock(v.bars.at(-1).t,5)));
    $('Last').classList.toggle('on',!large);$('Big').classList.toggle('on',large);
    const out=[];
    for(const p of list){
      const el=document.createElement('div');
      el.className='fTrade '+(p.buy?'fBuy':'fSell');
      for(const value of [clock(p.t,12),fmt(p.p,priceDigits[v.symbol]),fmt(p.q,3),compact(p.q*p.p)]){
        const cell=document.createElement('span');cell.textContent=value;el.append(cell);
      }
      el.title=(p.buy?'Покупка':'Продажа')+' · '+fmt(p.p*p.q,5)+' USDT';
      out.push(el);
    }
    $('Prints').replaceChildren(...out);
  }
  function diagnostics(v){
    const d=v.timing, c=d.clock;
    const ms=x=>Number.isFinite(x)?fmt(x,0)+' мс':'—';
    const ws=v.channel==='open'&&d.reliable&&d.samples>0;
    const suspect=ws&&(d.median<0||d.p95<0);
    const delay=ws&&!suspect?ms(d.median):'—';
    put('Health',(v.polling?'Резерв':v.channel==='closing'?'Поток закрывается':!d.samples?'Ожидание':!d.reliable?'Проверка часов':suspect?'Проверь часы':'Лента ≈ '+delay)+'　·　Связь ›');
    put('Channel',({open:'WebSocket',rest:'Снимки REST',closing:'Поток закрывается',connecting:'Подключение',stopped:'Остановлено'})[v.channel]+' · '+v.symbol);
    put('Latency',ws&&!suspect?'≈ '+delay+' / '+ms(d.p95):'—');
    put('Precision',d.reliable?'±'+ms(Math.ceil(d.uncertainty)):'Нет точной оценки');
    put('Clock',c?signed(c.offset,0)+' мс / '+ms(c.rtt):'Нет замера');
    put('Raw',v.polling?'—':ms(d.raw50)+' / '+ms(d.raw95));
    put('Sample',v.polling?'—':fmt(d.samples,0));
    put('Issues',[v.gaps,v.skipped,v.invalid].join(' / '));
    put('RecentIssue',v.lastIssue?clock(v.lastIssue,12)+' UTC':'Нет');
    const age=t=>t==null||!d.reliable?'—':fmt((v.exchangeNow-t)/1000,1)+' с';
    put('TradeAge',age(v.latest?.t));
    put('OIAges',v.last&&d.reliable?fmt((v.last.received+c.offset-v.last.t)/1000,1)+' с / '+age(v.last.t):'—');
    put('Reason',v.polling?'Резервные снимки не дают время события E. Задержка потока неизвестна.':
      !d.reliable?'Пока нет надёжной сверки с биржей. Возраст на основном экране рассчитан по местным часам.':
      suspect?'Оценка отрицательная. Проверь время устройства.':
      v.stale?'Нет свежего события. Статистика отражает недавние сообщения.':
      'Оценка от события на бирже до получения. Экран обновляется раз в секунду.');
  }
  function render(){
    const at=linked?(linked.time-archive.start)/60000:+$('At').value,v=feed?feed.frame():Tape.archive(archive,$('Pair').value,at,span);
    lastView=v;
    const coin=v.symbol.slice(0,-4),amount=v.buy+v.sell;
    const age=v.last?Math.round(((v.exchangeNow??v.time)-v.last.t)/1000):null;
    $('Health').hidden=!feed;
    $('Retry').hidden=!feed||!v.polling;
    if(feed)diagnostics(v);
    const windowText=feed?'60с':span===60?'1ч':span+'м';
    put('Unit',coin);put('Time',!feed&&at===1440?'24:00':clock(v.time,feed?8:5));
    put('Price',fmt(v.price,priceDigits[v.symbol]));put('Date',feed?'Текущий рынок':'18 мая 2025');
    put('DeltaLabel','Δ USDT · '+windowText);put('Delta',compact(v.delta));tint('Delta',v.delta);
    $('Delta').title=signed(v.delta,5)+' USDT';
    put('Count',fmt(v.count,0)+' агрег. · '+(v.complete?(feed?'без сбоев за 60 с':'окно целиком'):'неполное окно'));
    put('OiLabel','OI · '+coin);put('OI',v.last?fmt(v.last.v,3):'—');
    put('Stamp',v.last?'Метка '+clock(v.last.t):'Нет метки');
    put('ChangeLabel',feed?'Изм. OI · серия':'Изм. OI · '+windowText);put('Change',v.change==null?'—':signed(v.change,3)+'%');tint('Change',v.change);
    put('Age',v.last?(age<0?'Проверь часы':('Возраст '+(feed?age+' с':Math.floor(age/60)+' мин'))):'Нет данных');
    put('Buy',amount?compact(v.buy):'—');put('Sell',amount?compact(v.sell):'—');
    $('Mix').style.width=(amount?100*v.buy/amount:50)+'%';
    put('Basis',amount?(100*v.buy/amount).toFixed(1)+'% · '+windowText:'—');
    $('Scrub').hidden=!!feed;
    for(const k of ['Back','Next','Reset','At','Live','Archive'])$(k).hidden=!!linked;
    put('Exit',linked?'← К этапу':'Скринер →');
    $('Back').disabled=at===1;$('Next').disabled=at===1440;
    for(const n of [5,15,60])$(n).classList.toggle('on',n===span);
    $('Archive').classList.toggle('on',!feed);$('Live').classList.toggle('on',!!feed);
    put('Live',feed?'Остановить':'Подключить рынок');
    if(feed){
      const errors=[v.channel==='closing'?'Соединение закрывается':v.tapeError||(!v.latest?'Ожидание сделок':v.stale?'Лента устарела':''),v.oiError||(!v.last?'Ожидание OI':v.staleOI?'OI устарел':''),v.disrupted?'Сбой за 60 с':''].filter(Boolean);
      const ago=v.latest?(v.exchangeNow-v.latest.t)/1000:null;
      put('Diff',v.latest?'Сделка '+clock(v.latest.t,12)+' · '+(ago<0?'проверь часы':fmt(ago,1)+' с назад'+(v.timing.reliable?'':' (≈)')):'Нет записей ленты');
      put('Quality',v.last?'OI получен '+clock(v.last.received,12):'Ожидание OI');
      put('Foot',v.polling?'До 1 000 агрегатов раз в 10 с. Возможны пропуски. «Вернуть поток» начнёт новый сеанс. Сохрани нужный снимок заранее.':'Агрегаты Binance · обновление экрана раз в секунду. OI запрашивается каждые 15 секунд.');
      put('Notice',v.polling?['Резерв · неполное окно',...errors].join(' · '):errors.length?errors.join(' · '):!v.timing.reliable?'Время по устройству · точность часов не подтверждена':'Текущие данные · Binance USDⓈ-M · только чтение · без заявок');
      $('Notice').className=errors.length||v.polling||!v.timing.reliable?'fWarn':'';
      $('Age').className=v.staleOI?'fWarn':'';$('Count').className=v.stale||!v.complete?'fWarn':'';
      $('Price').className=v.stale?'fWarn':'';
    }else{
      put('Diff','Δ свечей '+compact(v.candle)+' · разница '+signed(v.discrepancy,5)+' USDT');
      put('Quality','OI до среза · шаг 5м');
      put('Foot',coin==='BTC'?'За сутки в агрегатах на 0,582 BTC меньше, чем в отдельных сделках.':'Лента и свечи сверены за сутки. На границе минуты суммы могут отличаться.');
      put('Notice','Архив · 18 мая 2025 · Binance USDⓈ-M · время получения неизвестно · вне сигналов A1');
      $('Notice').className='';$('Age').className='';$('Count').className=v.complete?'':'fWarn';$('Price').className='';
    }
    $('Diff').className=!feed&&v.discrepancy?'fWarn':'';
    plot(v);tape(v);
  }
  function stop(){
    if($('Status').open)$('Status').close();
    clearInterval(refresh);
    if(feed)feed.close();
    feed=null;reset=true;hover=null;
  }
  function modes(live,sym){
    const options=(live?Tape.symbols:Object.keys(archive.markets));
    $('Pair').replaceChildren(...options.map(s=>new Option(s,s)));
    $('Pair').value=options.includes(sym)?sym:'ETHUSDT';
  }
  function historyView(){
    const sym=$('Pair').value;stop();modes(false,sym);render();
  }
  function connect(){
    const sym=$('Pair').value;stop();modes(true,sym);
    feed=startFlow($('Pair').value,window);
    refresh=setInterval(render,1000);render();
  }
  function leave(){stop();active=false;lab.close();linked=null}
  function open(){
    if(!lab.open)lab.showModal();
    active=true;historyView();
  }
  window.flowAt=(symbol,time)=>{
    if(!archive.markets[symbol]||time<=archive.start||time>archive.start+86400000||time%60000)return;
    linked={symbol,time};span=60;large=false;stop();
    modes(false,symbol);$('At').value=(time-archive.start)/60000;
    if(!lab.open)lab.showModal();
    active=true;render();
  };
  $('Retry').onclick=()=>{if(feed&&lastView.polling&&!linked)connect()};
  $('Health').onclick=()=>$('Status').showModal();
  $('Dismiss').onclick=()=>$('Status').close();
  $('Open').onclick=open;$('Exit').onclick=leave;lab.oncancel=e=>{e.preventDefault();leave()};
  $('Help').onclick=()=>$('Sheet').showModal();$('Close').onclick=()=>$('Sheet').close();
  $('Live').onclick=()=>feed?historyView():connect();$('Archive').onclick=historyView;
  $('Pair').onchange=()=>{reset=true;if(feed)connect();else render()};
  $('At').oninput=()=>{reset=true;render()};
  for(const [k,n] of [['Back',-1],['Next',1],['Reset',0]])$(k).onclick=()=>{
    $('At').value=n?Math.min(1440,Math.max(1,+$('At').value+n)):1050;reset=true;render();
  };
  for(const n of [5,15,60])$(n).onclick=()=>{span=n;render()};
  $('Big').onclick=()=>{large=true;tape(lastView)};$('Last').onclick=()=>{large=false;tape(lastView)};
  $('Save').onclick=()=>{
    const v=lastView,payload={schema:'hq.flow.1',usedInDecision:false,linked,source:'Binance USDⓈ-M',timestampUnit:'ms UTC',archiveHashes:feed?null:archive.sha256,
      note:'Aggregate subset. Missing receipt times are unknown. Charts and screen values only.',view:v};
    const a=document.createElement('a');a.download='Flow-'+v.symbol+'-'+v.time+'.json';
    a.href=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),5000);
  };
  window.addEventListener('pagehide',stop);
  document.addEventListener('visibilitychange',()=>{if(active&&document.hidden&&feed){historyView();put('Notice','Соединение остановлено при скрытии вкладки. Открыт архив.')}});
  open();
}
