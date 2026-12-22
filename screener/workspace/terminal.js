'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const duration = {'5m':300000,'15m':900000,'1h':3600000,'4h':14400000};
  const key = 'sm.workspace.1';
  const valid = s => typeof s === 'string' && /^[A-Z0-9]{1,28}USDT$/.test(s);
  const short = s => s.slice(0,-4);
  const stamp = ms => new Date(ms).toISOString().slice(0,16).replace('T',' ');
  const num = n => n.toLocaleString('en-US',{maximumFractionDigits:8}).replaceAll(',',' ');
  const volume = v => v>=1e9?(v/1e9).toFixed(2)+'B':v>=1e6?(v/1e6).toFixed(1)+'M':v>=1000?(v/1e3).toFixed(1)+'K':num(v);
  const pct = p => (p>0?'+':'')+p.toFixed(2)+'%';
  const color = p => p>=0?'up':'down';
  const star = '<svg><use href="#star"/></svg>';
  let pref = {};
  try {
    pref = JSON.parse(localStorage.getItem(key)) || {};
    if(!pref.stars) pref.stars = JSON.parse(localStorage.getItem('scr001.watch'));
  } catch { pref = {}; }
  let stars = new Set(Array.isArray(pref.stars)?pref.stars.filter(valid):[]);
  let mode = pref.mode==='market'?'market':'archive';
  let tf = Object.hasOwn(duration,pref.tf)?pref.tf:'15m';
  let symbol = valid(pref.symbol)?pref.symbol:'BTCUSDT';
  let sort = ['symbol','price','vol','pct'].includes(pref.sort)?pref.sort:'vol';
  let dir = pref.dir===1?1:-1;
  let pinned = false, pairs = [], rows = [], time = 0, captured = 0;
  let ticket = 0, request, timer, pending = false;
  const chart = window.createChart($('chart'),hover);

  function save(){
    try{localStorage.setItem(key,JSON.stringify({stars:[...stars],tf,symbol,mode,sort,dir}))}
    catch{$('storage').textContent='Настройки не сохранены'}
  }
  function state(text,cls=''){
    $('status').textContent=text;
    $('status').className=cls;
  }
  function hover(bar){
    const b=bar || rows.at(-1);
    $('ohlc').style.setProperty('--c',b&&b.c>=b.o?'var(--up)':'var(--down)');
    $('ohlc').innerHTML=b?'<span>'+stamp(b.t).slice(5)+'</span>'+
      ['o','h','l','c','v'].map(k=>'<span>'+(k==='v'?'Объём':k.toUpperCase())+'<em>'+
        (k==='v'?volume(b.v)+' USDT':num(b[k]))+'</em></span>').join(''):'';
  }
  function press(el,on,cls='on'){
    el.classList.toggle(cls,on);
    el.setAttribute('aria-pressed',String(on));
  }
  function drawList(){
    const q=$('find').value.trim().toUpperCase().replace('/','');
    const list=pairs.filter(p=>p.symbol.includes(q)&&(!pinned||stars.has(p.symbol)))
      .sort((a,b)=>dir*(sort==='symbol'?a.symbol.localeCompare(b.symbol):a[sort]-b[sort]));
    $('count').textContent=list.length;
    press($('fav'),pinned,'starred');
    document.querySelectorAll('[data-key]').forEach(el=>{
      el.classList.toggle('sorted',el.dataset.key===sort);
      el.textContent=el.textContent.replace(/[↑↓]/g,'')+(el.dataset.key===sort?(dir===1?'↑':'↓'):'');
    });
    $('rows').innerHTML=list.map(p=>{
      const s=p.symbol, name=short(s), marked=stars.has(s);
      return '<div class="row '+(s===symbol?'current':'')+'">'+
        '<button aria-label="Избранное '+name+'" aria-pressed="'+marked+'" class="'+(marked?'starred':'')+'" data-star="'+s+'">'+star+'</button>'+
        '<button class="choose" data-symbol="'+s+'"><b>'+name+'</b><span>'+num(p.price)+'</span><span>'+volume(p.vol)+'</span><span class="'+color(p.pct)+'">'+pct(p.pct)+'</span></button></div>';
    }).join('')||'<div class="empty">'+(!pairs.length?(pending?'Загрузка…':'Нет данных рынка'):q?'Ничего не найдено':'В избранном пока нет монет')+'</div>';
  }
  function paint(){
    press($('archive'),mode==='archive');press($('market'),mode==='market');
    $('refreshBtn').hidden=mode!=='market';
    $('refreshBtn').disabled=pending;
    $('pair').innerHTML=short(symbol)+'<span> / USDT</span>';
    press($('pin'),stars.has(symbol),'starred');
    document.querySelectorAll('[data-tf]').forEach(el=>press(el,tf===el.dataset.tf));
    drawList();
    const p=pairs.find(x=>x.symbol===symbol);
    $('summary').hidden=!p;
    if(p){
      const pos=p.high===p.low?50:Math.max(0,Math.min(100,100*(p.price-p.low)/(p.high-p.low)));
      $('summary').innerHTML='<div class="spread"><b>'+short(symbol)+' · Диапазон 24ч</b><span class="'+color(p.pct)+'">'+pct(p.pct)+'</span></div>'+
        '<div class="range" style="--pos:'+pos+'%"></div><div class="spread dim"><span>'+num(p.low)+'</span><span>'+num(p.high)+'</span></div>';
    }
  }
  function historical(){
    return Object.entries(historyData).map(([symbol,series])=>{
      const day=series['5m'].slice(-288),price=day.at(-1)[4];
      return {symbol,price,pct:100*(price/day[0][1]-1),vol:day.reduce((a,b)=>a+b[5],0),
        high:Math.max(...day.map(r=>r[2])),low:Math.min(...day.map(r=>r[3]))};
    });
  }
  async function get(path,signal){
    const r=await fetch('https://fapi.binance.com/fapi/v1/'+path,{signal,cache:'no-store',credentials:'omit'});
    if(!r.ok) throw Error('HTTP '+r.status);
    return r.json();
  }
  async function market(signal){
    const [info,tickers,clock]=await Promise.all(['exchangeInfo','ticker/24hr','time'].map(p=>get(p,signal)));
    const T=clock.serverTime;
    if(!Number.isSafeInteger(T)||Math.abs(Date.now()-T)>120000) throw Error('Проверь системное время');
    const symbols=new Set(info.symbols.filter(x=>x.status==='TRADING'&&x.contractType==='PERPETUAL'&&valid(x.symbol)).map(x=>x.symbol));
    const data=tickers.filter(x=>symbols.has(x.symbol)&&Math.abs(x.closeTime-T)<120000)
      .map(x=>({symbol:x.symbol,price:+x.lastPrice,high:+x.highPrice,low:+x.lowPrice,vol:+x.quoteVolume,pct:+x.priceChangePercent}))
      .filter(p=>[p.price,p.high,p.low,p.vol,p.pct].every(Number.isFinite)&&p.low>0&&p.high>=p.price&&p.low<=p.price&&p.vol>0);
    if(!data.length||new Set(data.map(x=>x.symbol)).size!==data.length) throw Error('Биржа вернула пустой или некорректный список');
    return {data,T};
  }
  function check(data,step,end){
    if(!data.length || data.at(-1).t+step!==end) throw Error('Нет последней закрытой свечи');
    for(let i=0;i<data.length;i++){
      const {t,o,h,l,c,v}=data[i];
      if(![t,o,h,l,c,v].every(Number.isFinite)||t%step||t!==end-step*(data.length-i)||
        l<=0||l>Math.min(o,c)||h<Math.max(o,c)||v<0) throw Error('Нарушен порядок или целостность свечей');
    }
    return data;
  }
  async function series(signal){
    const step=duration[tf], end=Math.floor(time/step)*step;
    if(mode==='archive') return check(historyData[symbol][tf].map(([t,o,h,l,c,v])=>({t,o,h,l,c,v})),step,end);
    const data=await get('klines?symbol='+symbol+'&interval='+tf+'&limit=360&endTime='+(end-1),signal);
    return check(data.map(r=>{
      if(r[6]!==r[0]+step-1||r[6]>=end||[1,2,3,4,7].some(i=>r[i]==null||r[i]===''))throw Error('Некорректная свеча');
      return {t:r[0],o:+r[1],h:+r[2],l:+r[3],c:+r[4],v:+r[7]};
    }),step,end);
  }
  function stale(){
    if(mode==='market'&&!pending&&rows.length&&(!navigator.onLine||Date.now()-captured>90000))
      state('Устарело · снимок '+stamp(time).slice(-5)+' UTC','fail');
  }
  async function load(refresh=false){
    const id=++ticket;
    request?.abort();clearTimeout(timer);
    const ctrl=request=new AbortController();
    timer=setTimeout(()=>ctrl.abort(),12500);
    pending=true;
    rows=[];hover(null);
    $('asof').textContent='';
    $('message').hidden=false;$('message').textContent='Загрузка свечей…';
    if(refresh){pairs=[];time=0}
    paint();
    state(mode==='archive'?'Архив · 31 мая 2025 · UTC':'Запрос к Binance…');
    try {
      if(mode==='archive'){
        time=1748736000000;pairs=historical();
      }else if(!time){
        const snap=await market(ctrl.signal);
        if(id!==ticket)return;
        pairs=snap.data;time=snap.T;captured=Date.now();
      }
      if(!pairs.some(p=>p.symbol===symbol))symbol=pairs.find(p=>p.symbol==='BTCUSDT')?.symbol||pairs[0].symbol;
      paint();
      const next=await series(ctrl.signal);
      if(id!==ticket)return;
      rows=next;
      const digits=Math.min(8,Math.max(0,...rows.flatMap(b=>[b.o,b.h,b.l,b.c].map(x=>(x.toFixed(8).replace(/0+$/,'').split('.')[1]||'').length))));
      chart.setData(rows,tf,digits);hover(null);
      $('message').hidden=true;
      $('asof').textContent='Закрытие последней свечи · '+stamp(rows.at(-1).t+duration[tf])+' UTC';
      if(mode==='market')state('Снимок рынка · '+new Date(time).toISOString().slice(11,19)+' UTC','ok');
      save();
    }catch(e){
      if(id!==ticket)return;
      rows=[];hover(null);
      state(mode==='archive'?'Ошибка архива':'Рынок недоступен','fail');
      $('message').textContent=(ctrl.signal.aborted?'Время ожидания истекло':e.message)+' · '+(mode==='market'?'Обнови снимок или открой архив':'Проверь файл');
    }finally{
      if(id===ticket){pending=false;clearTimeout(timer);paint();stale()}
    }
  }
  function pin(s){if(stars.has(s))stars.delete(s);else stars.add(s);paint();save()}
  function tab(list){document.body.classList.toggle('list',list);press($('showList'),list);press($('showChart'),!list)}
  $('showList').onclick=()=>tab(true);$('showChart').onclick=()=>tab(false);
  $('rows').onclick=e=>{
    const b=e.target.closest('button');if(!b)return;
    if(b.dataset.star)pin(b.dataset.star);
    else if(b.dataset.symbol){symbol=b.dataset.symbol;tab(false);load()}
  };
  $('period').onclick=e=>{if(e.target.dataset.tf){tf=e.target.dataset.tf;load()}};
  $('sort').onclick=e=>{
    const k=e.target.dataset.key;if(!k)return;
    dir=sort===k?-dir:k==='symbol'?1:-1;sort=k;drawList();save();
  };
  $('find').oninput=drawList;
  $('fav').onclick=()=>{pinned=!pinned;drawList()};
  $('pin').onclick=()=>pin(symbol);
  $('less').onclick=()=>chart.zoom(.8);$('more').onclick=()=>chart.zoom(1.25);$('fit').onclick=()=>chart.reset();
  for(const m of ['archive','market'])$(m).onclick=()=>{
    if(m===mode)return;
    mode=m;pinned=false;$('find').value='';load(true);
  };
  $('refreshBtn').onclick=()=>load(true);
  addEventListener('offline',stale);
  addEventListener('online',()=>{if(mode==='market')load(true)});
  setInterval(stale,5000);
  load(true);
})();
