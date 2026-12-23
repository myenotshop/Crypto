'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const duration = {'1m':60000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000};
  const {prefs:key,stamp,zone,validSymbol:valid}=Workspace;
  const short = s => s.slice(0,-4);
  const num = n => n.toLocaleString('en-US',{maximumFractionDigits:8}).replaceAll(',',' ');
  const volume = v => v>=1e9?(v/1e9).toFixed(2)+'B':v>=1e6?(v/1e6).toFixed(1)+'M':v>=1000?(v/1e3).toFixed(1)+'K':num(v);
  const pct = p => (p>0?'+':'')+p.toFixed(2)+'%';
  const color = p => p>=0?'up':'down';
  const star = '<svg><use href="#star"/></svg>';
  let pref = {};
  try {
    pref = JSON.parse(localStorage.getItem(key)) || {};
    Workspace.showUTC(pref.zone==='UTC');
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

  let cutoff = 0, replayOrigin = null, frozen=null;
  const preferences=()=>({stars:[...stars],tf,symbol,mode,sort,dir,zone:zone()});
  const validSettings=p=>p&&Array.isArray(p.stars)&&p.stars.every(valid)&&valid(p.symbol)&&
    typeof p.tf==='string'&&Object.hasOwn(duration,p.tf)&&['symbol','price','vol','pct'].includes(p.sort)&&
    [1,-1].includes(p.dir)&&['Киев','UTC'].includes(p.zone)&&['market','archive'].includes(p.mode);
  function restoreSettings(p){
    stars=new Set([...stars,...p.stars]);tf=p.tf;sort=p.sort;dir=p.dir;
    if(pairs.some(x=>x.symbol===p.symbol))symbol=p.symbol;
    Workspace.showUTC(p.zone==='UTC');save();load();
  }
  // Read selection only. Plan requests never mutate the screener or the journal.
  window.planContext=()=>({symbol,mode,cutoff,frozen:!!frozen,available:!pending&&rows.length>0,
    async candles(pair,begin,end,signal){
      if(!valid(pair)||begin%60000||end%60000||end<=begin||end-begin>420*60000)
        throw Error('Проверь границы проверки');
      const count=(end-begin)/60000;
      const raw=await get('klines?symbol='+encodeURIComponent(pair)+'&interval=1m&limit='+count+'&startTime='+begin+'&endTime='+(end-1),signal);
      if(!Array.isArray(raw)||raw.length!==count)throw Error('В ответе не хватает минут');
      const a=raw.map(r=>{
        if(r[6]!==r[0]+59999||[1,2,3,4,7].some(i=>r[i]==null||r[i]===''))throw Error('Некорректная свеча');
        return {t:r[0],o:+r[1],h:+r[2],l:+r[3],c:+r[4],v:+r[7]};
      });
      return check(a,60000,end).map(({t,o,h,l,c,v})=>[t,o,h,l,c,v]);
    },
    async clock(signal){
      const {serverTime}=await get('time',signal);
      if(!Number.isSafeInteger(serverTime)||Math.abs(Date.now()-serverTime)>120000)throw Error('Проверь системное время');
      return serverTime;
    }
  });
  function leaveFrame(){frozen=null;cutoff=0;replayOrigin=null}
  $('zone').onclick=()=>{Workspace.showUTC(zone()!=='UTC');save();load()};
  $('frameExit').onclick=()=>{leaveFrame();load(true)};
  $('framePeer').onclick=()=>{symbol=symbol===frozen.symbol?'BTCUSDT':frozen.symbol;load()};
  const activity = setupActivity({
    preferences,validSettings,restoreSettings,frozen:()=>!!frozen,
    choose(s,end,record){
      if(record){
        frozen=record;symbol=s;tf='1m';cutoff=0;replayOrigin=null;
        tab(false);load();return true;
      }
      if(mode==='market'&&!pairs.some(p=>p.symbol===s))return false;
      frozen=null;symbol=s; tf='5m'; cutoff=end;
      replayOrigin=end?{symbol:s,end}:null;
      tab(false); load();
      return true;
    },
    getSelection:()=>symbol,
    replayUntil:()=>cutoff,
    busy:()=>pending,
    onResult(snapshot, tickers){
      if(mode!=='market')return;
      // The chart and snapshot share the same boundary, even during a slow response.
      const allowed=new Set(snapshot.active.concat(snapshot.hidden).map(r=>r.symbol).filter(valid));
      const data=makePairs(tickers,allowed,snapshot.evalAt);
      if(!data.length)return;
      time=snapshot.evalAt;captured=Date.now();pairs=data;
      load();
    }
  });
  function save(){
    try{localStorage.setItem(key,JSON.stringify(preferences()))}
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
    const saved=frozen?.frame;
    const shown=saved?[[saved.symbol,saved.asset],['BTCUSDT',saved.btc]].filter(([,r])=>r).map(([symbol,r])=>{
      const price=r.at(-1)[3];
      return {symbol,price,pct:100*(price/r[0][0]-1),vol:r.reduce((a,b)=>a+b[4],0)};
    }):pairs;
    const list=shown.filter(p=>p.symbol.includes(q)&&(!pinned||stars.has(p.symbol)))
      .sort((a,b)=>dir*(sort==='symbol'?a.symbol.localeCompare(b.symbol):a[sort]-b[sort]));
    $('count').textContent=list.length;
    $('partial').hidden=!cutoff&&!saved;
    if(saved)$('partial').textContent='Снимок за 65 минут до '+stamp(saved.end).slice(5)+' '+zone();
    if(cutoff)$('partial').textContent='Цены и оборот до '+stamp(cutoff).slice(5)+' '+zone()+' за доступные '+Math.min(1440,historyData.BTCUSDT['1m'].filter(r=>r[0]+60000<=cutoff).length)+' свечей 1м';
    press($('fav'),pinned,'starred');
    document.querySelectorAll('[data-key]').forEach(el=>{
      el.classList.toggle('sorted',el.dataset.key===sort);
      el.textContent=el.textContent.replace(/[↑↓]/g,'')+(el.dataset.key===sort?(dir===1?'↑':'↓'):'');
    });
    $('rows').innerHTML=list.map(p=>{
      const s=p.symbol, name=short(s), marked=stars.has(s);
      return '<div class="row '+(s===symbol?'current':'')+'">'+
        '<button aria-label="Избранное '+name+'" aria-pressed="'+marked+'" class="'+(marked?'starred':'')+'" data-star="'+s+'">'+star+'</button>'+
        '<button class="choose" data-symbol="'+s+'"><b>'+name+'</b><span'+(p.age>=120000?' class="aged" title="Последняя сделка более двух минут назад"':'')+'>'+num(p.price)+'</span><span>'+volume(p.vol)+'</span><span class="'+color(p.pct)+'">'+pct(p.pct)+'</span></button></div>';
    }).join('')||'<div class="empty">'+(!pairs.length?(pending?'Загрузка…':'Нет данных рынка'):q?'Ничего не найдено':'В избранном пока нет монет')+'</div>';
  }
  function paint(){
    press($('archive'),mode==='archive');press($('market'),mode==='market');
    $('zone').textContent=zone();
    $('plOpen').disabled=pending||!!frozen||!rows.length;
    $('plOpen').title=frozen?'Снимок без будущих минут. Вернись к рынку.':'Проверить план по '+symbol;
    $('frameBar').hidden=!frozen;
    $('refreshBtn').hidden=mode!=='market'||!!frozen;
    if(frozen){
      $('frameTime').textContent='Снимок · '+stamp(frozen.detectedAt,true).slice(5)+' '+zone();
      $('framePeer').hidden=!frozen.frame.btc;
      $('framePeer').textContent=symbol===frozen.symbol?'BTC':short(frozen.symbol);
    }
    $('refreshBtn').disabled=pending||activity.scanning();
    $('pair').innerHTML=short(symbol)+'<span> / USDT</span>';
    press($('pin'),stars.has(symbol),'starred');
    document.querySelectorAll('[data-tf]').forEach(el=>{
      press(el,tf===el.dataset.tf);
      el.disabled=!!frozen&&!['1m','5m'].includes(el.dataset.tf);
    });
    $('replay').hidden=!cutoff;
    if(cutoff){
      $('replayTime').textContent='Разбор · '+stamp(cutoff).slice(5)+' '+zone();
      $('nextBar').textContent=tf==='1m'?'+ 1м':'+ 5м';
      $('nextBar').disabled=cutoff>=1748736000000;
    }
    activity.paint(mode);
    drawList();
    const p=!frozen&&pairs.find(x=>x.symbol===symbol);
    $('summary').hidden=!p||!!cutoff;
    const why=frozen?'':[p?.age>=120000?'На момент снимка последняя сделка была '+Math.floor(p.age/60000)+' мин назад.':'',activity.describe(symbol)].filter(Boolean).join(' ');
    $('detail').hidden=!why;
    $('detail').textContent=why;
    if(p){
      const pos=p.high===p.low?50:Math.max(0,Math.min(100,100*(p.price-p.low)/(p.high-p.low)));
      $('summary').innerHTML='<div class="spread"><b>'+short(symbol)+' · Диапазон 24ч</b><span class="'+color(p.pct)+'">'+pct(p.pct)+'</span></div>'+
        '<div class="range" style="--pos:'+pos+'%"></div><div class="spread dim"><span>'+num(p.low)+'</span><span>'+num(p.high)+'</span></div>';
    }
  }
  function historical(){
    return Object.entries(historyData).map(([symbol,series])=>{
      // A one-minute step must never expose the close or volume of the unfinished M5.
      const day=cutoff?series['1m'].filter(r=>r[0]+60000<=cutoff).slice(-1440):series['5m'].slice(-288);
      const price=day.at(-1)[4];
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
    return {data:makePairs(tickers,symbols,T),T};
  }
  function makePairs(tickers,symbols,T){
    const data=tickers.filter(x=>symbols.has(x.symbol)&&Number.isFinite(x.closeTime)&&x.closeTime>0&&x.closeTime<=T+120000)
      .map(x=>({symbol:x.symbol,age:T-x.closeTime,price:+x.lastPrice,high:+x.highPrice,low:+x.lowPrice,vol:+x.quoteVolume,pct:+x.priceChangePercent}))
      .filter(p=>[p.price,p.high,p.low,p.vol,p.pct].every(Number.isFinite)&&p.low>0&&p.high>=p.price&&p.low<=p.price&&p.vol>0);
    if(!data.some(x=>x.age<120000)||new Set(data.map(x=>x.symbol)).size!==data.length) throw Error('Биржа вернула пустой или некорректный список');
    return data;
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
    const step=duration[tf], end=Math.floor((cutoff||time)/step)*step;
    if(frozen){
      const data=symbol===frozen.symbol?frozen.frame.asset:frozen.frame.btc;
      return check(Workspace.bars(data,frozen.T,tf),step,frozen.T);
    }
    if(mode==='archive') return check(historyData[symbol][tf].filter(r=>r[0]<end).slice(-360).map(([t,o,h,l,c,v])=>({t,o,h,l,c,v})),step,end);
    const data=await get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&limit=360&endTime='+(end-1),signal);
    return check(data.map(r=>{
      if(r[6]!==r[0]+step-1||r[6]>=end||[1,2,3,4,7].some(i=>r[i]==null||r[i]===''))throw Error('Некорректная свеча');
      return {t:r[0],o:+r[1],h:+r[2],l:+r[3],c:+r[4],v:+r[7]};
    }),step,end);
  }
  function stale(){
    if(mode==='market'&&!frozen&&!pending&&rows.length&&(!navigator.onLine||Date.now()-captured>90000||
      Math.floor((time+Date.now()-captured)/duration[tf])!==Math.floor(time/duration[tf])))
      state('Устарело · снимок '+stamp(time).slice(-5)+' '+zone(),'fail');
  }
  async function load(refresh=false){
    $('sort').querySelector('[data-key=pct]').firstChild.textContent=(frozen?'65м':cutoff?'Период':'24ч')+(sort==='pct'?(dir===1?'↑':'↓'):'');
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
    state(mode==='archive'?'Архив · 31 мая 2025 · '+zone():'Запрос к Binance…');
    try {
      if(mode==='archive'){
        time=1748736000000;pairs=historical();
      }else if(!time&&!frozen){
        const snap=await market(ctrl.signal);
        if(id!==ticket)return;
        pairs=snap.data;time=snap.T;captured=Date.now();
      }
      if(!frozen&&!pairs.some(p=>p.symbol===symbol)){
        if(mode==='market') throw Error('Нет данных по '+short(symbol)+'. Выбери другую пару');
        symbol='BTCUSDT';
      }
      paint();
      const next=await series(ctrl.signal);
      if(id!==ticket)return;
      rows=next;
      const digits=Math.min(8,Math.max(0,...rows.flatMap(b=>[b.o,b.h,b.l,b.c].map(x=>(x.toFixed(8).replace(/0+$/,'').split('.')[1]||'').length))));
      const mark=frozen?(symbol===frozen.symbol?frozen.T:0):(cutoff&&replayOrigin?.symbol===symbol?replayOrigin.end:0);
      chart.setData(rows,tf,digits,mark);hover(null);
      $('message').hidden=true;
      if(cutoff)state('Архив · разбор 31 мая 2025');
      $('asof').textContent='Закрытие последней свечи · '+stamp(rows.at(-1).t+duration[tf])+' '+zone();
      if(frozen){
        $('asof').style.color='';
        state('Сохранено · 65 минут · '+zone(),'ok');
        return;
      }
      if(mode==='market' && time%duration[tf]<SETTLE_MS){
        $('asof').textContent='Цена и объём ещё уточняются · обнови после '+stamp(time-time%duration[tf]+SETTLE_MS,true).slice(11)+' '+zone();
        $('asof').style.color='#edbd64';
      } else $('asof').style.color='';
      if(mode==='market')state('Снимок рынка · '+stamp(time,true).slice(11)+' '+zone(),'ok');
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
  $('nextBar').onclick=()=>{if(cutoff){if(tf!=='1m')tf='5m';cutoff=Math.min(cutoff+duration[tf],1748736000000);load()}};
  $('exitReplay').onclick=()=>{cutoff=0;replayOrigin=null;load()};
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
    leaveFrame();mode=m;pinned=false;$('find').value='';load(true);
  };
  $('refreshBtn').onclick=()=>load(true);
  addEventListener('offline',stale);
  addEventListener('online',()=>{if(mode==='market'&&!frozen)load(true)});
  setInterval(stale,5000);
  load(true);
})();
