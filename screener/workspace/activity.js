// Activity history is separate from both the legacy page and archive examples.
// Local safety margin, not a guarantee that the exchange cannot revise a bar.
const SETTLE_MS=40000;
function setupActivity(ui){
  const $=id=>document.getElementById(id);
  const {journal:KEY,stamp,zone,validate,validSymbol:safe}=Workspace;
  const fmt=n=>Number(n).toLocaleString('ru-RU',{maximumFractionDigits:2});
  let visible=false, openOnly=false, mode, token=0, pending=false, selected='',error='',note='';
  let autoFind=false,autoBusy=false,tried=0;
  let last=null, lastTime=0, abort, status='', failure=false, activeJournal;
  function archiveEvents(){
    const events=[];
    for(const [symbol,series] of Object.entries(historyData)){
      const list=series['5m'];
      for(let i=Math.max(12,list.length-288);i<list.length;i++){
        const [t,o,h,l,,v]=list[i];
        const sorted=list.slice(i-12,i).map(r=>r[5]).sort((a,b)=>a-b);
        const median=(sorted[5]+sorted[6])/2, ratio=v/median, range=100*(h-l)/o;
        if(median>0&&v>=+SCR.DEFAULT_CFG.min5&&ratio>=+SCR.DEFAULT_CFG.minRatio&&range>=+SCR.DEFAULT_CFG.minRange)
          events.push({id:symbol+t,symbol,detectedAt:t+300000,metrics:{range,ratio,q5:v,median}});
      }
    }
    return events.sort((a,b)=>b.detectedAt-a.detectedAt||b.metrics.ratio-a.metrics.ratio);
  }
  const archive=archiveEvents();
  function read(){
    const raw=localStorage.getItem(KEY);
    return raw===null?SCR.emptyJournal():validate(JSON.parse(raw));
  }
  function reload(){
    try {activeJournal=read();error=''}
    catch {activeJournal=null;error='Журнал не читается. Запись и импорт заблокированы, исходные данные сохранены.'}
  }
  function exclusive(fn){
    if(!navigator.locks) throw Error('Для безопасной записи нужен браузер с поддержкой Web Locks.');
    return navigator.locks.request(KEY,fn);
  }
  function commit(j){
    validate(j);
    const raw=JSON.stringify(j);
    try{
      localStorage.setItem(KEY,raw);
      if(localStorage.getItem(KEY)!==raw)throw Error();
    }
    catch{throw Error('Не удалось записать журнал. Проверь свободное место и разрешения браузера.')}
    activeJournal=j;
  }
  function showStatus(){
    const old=last&&(!navigator.onLine||Date.now()-lastTime>=90000||SCR.boundary(source.serverNow(),5)!==last.T);
    const text=mode==='archive'
      ?'31 мая 2025 · '+zone()+' · 5м. Оборот от 100 тыс. USDT и от 2× медианы за час, размах от 1%. Без спреда и фильтра за сутки. Выбери свечу для разбора.'
      :pending?status:failure?'Обновление не удалось. '+status+' Журнал не обновлён.':
       last?(old?'Устарело · ':'')+stamp(last.evalAt,true)+' '+zone()+' · всего пар '+last.checked+' · проверено по минутам '+last.detailed+' · без данных '+last.noData+' · совпадений '+last.active.length:
       'Проверка 5м вручную · '+zone()+'. Перед сменой файла сохрани JSON. Старую копию можно загрузить до первого скана.';
    $('scanStatus').textContent=mode==='archive'&&ui.replayUntil()
      ?'События до '+stamp(ui.replayUntil())+' '+zone()+' · 5м. Для полного списка нажми «К концу».'
      :text;
    if(mode==='market'&&autoFind){
      const wait=document.hidden||ui.frozen()||!navigator.onLine;
      $('scanStatus').textContent+=wait?' · Автопоиск на паузе.':' · Автопоиск по закрытым M5, пока вкладка видна.';
    }
    $('scanStatus').classList.toggle('fail',mode==='market'&&(failure||!!old||!navigator.onLine));
    $('notice').hidden=!(error||note)||mode==='archive';
    $('notice').textContent=error||note;
    $('episodes').classList.toggle('old',mode==='market'&&!!(failure||old||!last));
  }
  function element(tag,text){
    const node=document.createElement(tag);node.textContent=text;return node;
  }
  function paint(nextMode){
    if(nextMode!==mode){
      if(mode){token++;abort?.abort();selected='';note='';last=null;failure=false}
      mode=nextMode;
      if(mode==='market')reload();
    }
    const live=mode==='market';
    if(!live||error)autoFind=false;
    $('autoScan').hidden=!live;
    $('autoScan').disabled=!autoFind&&(!navigator.locks||!!error||ui.frozen());
    $('autoScan').classList.toggle('on',autoFind);
    $('autoScan').setAttribute('aria-pressed',String(autoFind));
    $('autoScan').textContent=autoFind?'Стоп поиска':'Автопоиск 5м';
    $('journal').classList.toggle('isAuto',autoFind);
    $('coins').classList.toggle('chosen',!visible);
    $('journal').classList.toggle('chosen',visible);
    $('activity').hidden=!visible;$('marketList').hidden=visible;$('fav').hidden=visible;
    for(const key of ['scan','onlyOpen','backup','restore'])$(key).hidden=!live;
    $('onlyOpen').classList.toggle('on',openOnly);
    $('scan').disabled=pending||ui.busy()||!!error||ui.frozen();
    $('backup').disabled=pending||!activeJournal||!!error;
    $('restore').disabled=pending||!!error;
    const until=ui.replayUntil();
    const records=live?(activeJournal?.ideas||[]):until?archive.filter(x=>x.detectedAt<=until):archive;
    $('events').textContent=records.length||'';
    if(!visible)return;
    showStatus();
    const list=live?records.filter(x=>!openOnly||x.state==='open').sort((a,b)=>b.detectedAt-a.detectedAt):records;
    const frag=document.createDocumentFragment();
    if(!list.length){
      const msg=element('div',error?'Нет доступа к журналу':openOnly?'Нет открытых наблюдений':'Пока нет записей');
      msg.className='empty';frag.append(msg);
    }
    for(const x of list){
      const b=document.createElement('button'),m=x.metrics;
      b.className='event'+((live||until)&&selected===x.id&&ui.getSelection()===x.symbol?' selected':'');
      b.dataset.pair=x.symbol;
      const line=document.createElement('span');
      line.append(element('b',x.symbol.slice(0,-4)),element('time',stamp(x.detectedAt).slice(live?5:11)),
        element('em',fmt(m.ratio)+'× объём'));
      b.append(line,element('small','Размах '+fmt(m.range)+'% · '+fmt(m.q5)+' USDT'));
      if(live){
        const gap=x.blocksSeen.some((t,i,a)=>i&&t-a[i-1]>300000);
        const status=x.closeReason==='interrupted'?'Разрыв · пропуски скана 5м — '+(x.missedBlocks??((x.closedT-x.lastSeenT)/300000-1))+' · исход неизвестен':
          x.closeReason==='rules_changed'?'Смена правил · исход неизвестен':
          x.state==='closed'?'Завершено '+stamp(x.closedAt).slice(5)+' · '+SCR.reasonText(x.closeReason):
          x.noData?'Нет данных с '+stamp(x.noData.since).slice(5):
          'Открыто на '+stamp(x.lastSeenAt).slice(5)+' · '+x.seenCount+' набл.';
        b.append(element('small',status+' · спред '+fmt(m.spread)+'%'));
        if(gap)b.append(element('small','В части интервалов не было подтверждения по монете'));
        b.title=x.frame?'Показать сохранённые 65 минут':'Старая запись без снимка · открыть текущий график';
        b.append(element('small',x.frame?'Снимок · 65 минут'+(x.frame.btc?' · BTC':''):'Без снимка · текущий график'));
      } else b.title='Показать свечи до этого события';
      b.onclick=()=>{
        const prev=selected;selected=x.id;note=live&&!x.frame?'На графике текущий снимок рынка. В карточке — данные на момент обнаружения.':'';
        if(!ui.choose(x.symbol,live?0:x.detectedAt,live&&x.frame?x:null)){
          selected=prev;note='Пары нет в текущем списке. Обнови рынок.';showStatus();
        }
      };
      frag.append(b);
      if(!live||x.frame){
        const action=element('button','Сценарии');action.className='scAction';
        try{
          const src=Scenario.make(x,live),a=Scenario.inspect(src);
          const editable=!live||(x.state==='open'&&!x.noData&&x.rulesVersion===SCR.DEFAULT_CFG.version);
          const available=a.choices.filter(c=>c.p).length;
          action.textContent=(editable&&available?'Разобрать':'Посмотреть')+' · '+(available?available+' из 2 сценариев':'причины отказа');
          action.onclick=()=>window.dispatchEvent(new CustomEvent('scenario',{detail:{src,editable}}));
        }catch(e){action.textContent='Без сценария · '+e.message;action.disabled=true}
        frag.append(action);
      }
    }
    $('episodes').replaceChildren(frag);
  }
  // SCR-001 calculations and their exact thresholds come from the audited code.
  class Source extends SCRLive.LiveSource {
    async syncTime(){
      await super.syncTime();
      const age=this.serverNow()%300000;
      if(age<SETTLE_MS){
        throw Error('Биржа уточняет свечу. Повтори через '+Math.max(20,Math.ceil((SETTLE_MS-age)/1000))+' с.');
      }
      // Refresh the whole 65-minute window. Never reuse a preliminary minute.
      this.minutes.clear();
    }
    async get(path,params,weight){
      if(abort?.signal.aborted)throw Error('Запрос остановлен');
      const res=await super.get(path,params,weight);
      if(path.endsWith('/time')&&Math.abs(res.data.serverTime-Date.now())>120000)throw Error('Проверь системное время.');
      if(path.endsWith('/exchangeInfo')){
        if(!Array.isArray(res.data?.symbols))throw Error('Нет списка контрактов.');
        res.data.symbols=res.data.symbols.filter(x=>safe(x?.symbol));
        this.ticks=new Map(res.data.symbols.map(x=>[x.symbol,Number(x.filters?.find(f=>f.filterType==='PRICE_FILTER')?.tickSize)]));
        const all=res.data.symbols.map(x=>x.symbol);
        if(new Set(all).size!==all.length||!all.includes('BTCUSDT'))throw Error('Список контрактов неполон.');
      }
      if(path.endsWith('/24hr')){
        if(!Array.isArray(res.data))throw Error('Нет суточных данных.');
        this.allTickers=res.data;
        this.tickers=res.data.filter(t=>safe(t?.symbol)&&Number.isFinite(t.closeTime)&&
          t.closeTime>0&&t.closeTime<=this.serverNow()+120000&&+t.quoteVolume>0&&+t.lowPrice>0&&
          +t.highPrice>=+t.lastPrice&&+t.lastPrice>=+t.lowPrice&&Number.isFinite(+t.priceChangePercent));
        const names=new Set(this.tickers.map(t=>t.symbol));
        if(!names.has('BTCUSDT')||names.size!==this.tickers.length||!this.tickers.some(t=>Math.abs(this.serverNow()-t.closeTime)<120000))throw Error('Неполные или повторные суточные данные.');
        res.data=this.tickers;
      }
      if(path.endsWith('/klines')&&Array.isArray(res.data)){
        const times=new Set();
        for(const r of res.data){
          if(!Array.isArray(r)||!Number.isSafeInteger(r[0])||r[6]!==r[0]+59999||times.has(r[0]))
            throw Error('Ошибка ряда минут.');
          times.add(r[0]);
        }
      }
      return res;
    }
  }
  const source=new Source({fetch:(url,opts)=>fetch(url,{...opts,signal:abort.signal})});
  async function scan(){
    if(pending||mode!=='market'||ui.busy()||ui.frozen())return;
    const id=++token;
    abort=new AbortController();
    const timeout=setTimeout(()=>abort.abort(),60000);
    pending=true;failure=false;note='';status='Проверка рынка…';paint(mode);$('refreshBtn').disabled=true;
    try{
      const snapshot=await source.refresh(msg=>{if(id===token){status='Сканирование · '+msg;showStatus()}});
      if(id!==token)return;
      if(snapshot.evalAt-snapshot.T<SETTLE_MS)throw Error('Во время запроса сменилась пятиминутка. Повтори после 40-й секунды.');
      if(snapshot.quality.sourceErrors.length)throw Error('Часть запросов не завершилась.');
      if(snapshot.noData>snapshot.checked/2)throw Error('Недоступно больше половины пар.');
      if(snapshot.quality.dupInResponse||snapshot.quality.unclosed)throw Error('Нарушена целостность ряда.');
      await exclusive(()=>{
        if(id!==token)return;
        if(!navigator.onLine)throw Error('Нет связи.');
        const journal=read();
        // Missing symbol alone is not adequate evidence of delisting.
        const present=new Set(snapshot.active.concat(snapshot.hidden).map(x=>x.symbol));
        for(const x of journal.ideas)if(x.state==='open'&&!present.has(x.symbol))snapshot.unlisted.push(x.symbol);
        const next=Workspace.apply(journal,snapshot,source.serverNow(),source.minutes);
        for(const x of next.ideas.slice(journal.ideas.length)){
          const tick=source.ticks?.get(x.symbol);
          if(Number.isFinite(tick)&&tick>0)x.priceTick=tick;
        }
        commit(next);
      });
      if(id!==token)return;
      last=snapshot;lastTime=Date.now();
    }catch(e){
      if(id===token){failure=true;status=abort.signal.aborted?'Истекло время запроса.':e.message;reload()}
    }finally{
      clearTimeout(timeout);pending=false;
      if(id===token&&!failure){
        try{ui.onResult(last,source.allTickers)}
        catch{note='Журнал записан. Список не обновился, проверь снимок рынка.'}
      }
      $('refreshBtn').disabled=ui.busy();paint(mode);
    }
  }
  $('journal').onclick=()=>{visible=true;if(mode==='market')reload();paint(mode)};
  $('coins').onclick=()=>{visible=false;paint(mode)};
  $('onlyOpen').onclick=()=>{openOnly=!openOnly;paint(mode)};
  $('scan').onclick=scan;
  // Poll the local clock only. One scheduled attempt per eligible exchange boundary.
  async function nextScan(){
    if(!autoFind||autoBusy||pending||mode!=='market'||error||document.hidden||
       !navigator.onLine||ui.frozen()||ui.busy()||Date.now()<source.backoffUntil)return;
    const now=source.serverNow(),T=SCR.boundary(now,5);
    if(now-T<SETTLE_MS+2000||now-T>270000||T<=tried||
       (activeJournal?.lastApplied?.T||0)>=T)return;
    autoBusy=true;
    try{
      await navigator.locks.request(KEY+':auto',{ifAvailable:true},async lock=>{
        if(!lock||!autoFind||pending||document.hidden||mode!=='market'||ui.frozen()||ui.busy())return;
        reload();if(error||activeJournal?.lastApplied?.T>=T){paint(mode);return}
        tried=T;await scan();
        if(failure&&source.backoffUntil>Date.now()){autoFind=false;paint(mode)}
      });
    }catch{autoFind=false;note='Автопоиск остановлен. Проверь доступ к хранилищу.';paint(mode)}
    finally{autoBusy=false}
  }
  $('autoScan').onclick=()=>{autoFind=!autoFind;paint(mode);nextScan()};
  document.addEventListener('visibilitychange',nextScan);
  addEventListener('online',nextScan);
  setInterval(nextScan,5000);
  $('backup').onclick=()=>{
    reload();
    if(!activeJournal){paint(mode);return}
    const payload={format:SCR.JOURNAL_VERSION,exported:new Date().toISOString(),journal:activeJournal,settings:ui.preferences()};
    const url=URL.createObjectURL(new Blob([JSON.stringify(payload)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='SmartMoney_Journal_'+Date.now()+'.json';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),5000);
  };
  $('restore').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const f=$('file').files[0];$('file').value='';if(!f)return;
    const id=token;
    try{
      if(f.size>8000000)throw Error('Файл больше 8 МБ.');
      const copy=JSON.parse(await f.text());
      if(copy?.format!==SCR.JOURNAL_VERSION)throw Error('Неизвестная версия копии.');
      const j=validate(copy.journal);
      if(j.lastApplied?.asOf>Date.now()+120000||(!j.ideas.length&&!copy.settings))throw Error('Пустая копия или неверное время.');
      const prefs=copy.settings;
      if(prefs!==undefined&&!ui.validSettings(prefs))throw Error('Неверные настройки в копии.');
      await exclusive(()=>{
        if(mode!=='market'||id!==token)throw Error('Выбор изменился. Повтори загрузку.');
        const current=read();
        if(current.ideas.length||current.lastApplied||current.seq)throw Error('В журнале уже есть данные. Перезапись отменена.');
        commit(j);last=null;failure=false;note='Восстановлено записей — '+j.ideas.length;
        if(prefs)ui.restoreSettings(prefs);
      });
    }catch(e){note='Копия не загружена. '+(e instanceof SyntaxError?'Проверь формат JSON.':e.message)}
    reload();paint(mode);
  };
  addEventListener('storage',e=>{if(e.key===KEY&&mode==='market'){reload();paint(mode)}});
  setInterval(()=>{if(visible&&mode==='market')showStatus()},4000);
  function describe(symbol){
    if(mode!=='market'||!last)return '';
    const time='Сканирование '+stamp(last.evalAt).slice(11)+' '+zone()+' · 5м · ';
    const row=last.active.concat(last.hidden).find(r=>r.symbol===symbol);
    if(!row)return time+'Нет данных о паре';
    const m=SCR.ideaMetrics(row);
    const info=SCR.reasonText(row.status);
    return time+info+(m.ratio==null?'':' · оборот '+fmt(m.ratio)+'× медианы')+
      (m.range==null?'':' · размах '+fmt(m.range)+'%')+
      (m.spread==null?'':' · спред '+fmt(m.spread)+'%');
  }
  return {paint,describe,scanning:()=>pending};
}
