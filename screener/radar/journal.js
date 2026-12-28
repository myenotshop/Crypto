// Event history is separate from the manual trading plan and the current, editable screen.
const historyUI=(()=>{
 const H=RadarHistory, storageKey='enot-radar-history-1';
 let journal=H.make(),raw=null,warning='',focusKey='',archive=null;
 try{
   raw=localStorage.getItem(storageKey);
   if(raw!==null)journal=H.make(raw);
 }catch{warning='Нет доступа или не удалось проверить старую историю. Новые записи только в этой вкладке.'}
 const signed=v=>(v>0?'+':'')+fmt(v)+'%';
 const stamp=kyivStamp;
 const resultLabel=(r,m)=>m.burst?(m.wave==='build'?'Всплеск на +':'Активность на +')+m.burst+'м':r.after.length>=3?'В следующие 3м без всплеска':r.issue?'Недостаточно данных':'Ждём 3 минуты';
 const status=(r,m)=>resultLabel(r,m)+(m.outcome?.late?' · задним числом':'')+
   (r.issue==='revised'?' · пересмотр свечей':'');
 const precise=kyivExact;
 const delay=point=>elapsedLabel(point.seen-point.closeAt);
 function availability(m){
   const point=m.outcome;
   if(!point)return '';
   return '<div class="'+(point.late?'wake':'sub')+'">Исход известен к '+precise(point.seen)+
     ' · через '+delay(point)+' после закрытия</div>';
 }
 function timeline(m){
   if(!m.points.length)return '';
   return '<ol class="receipts">'+m.points.map((a,i)=>
     '<li><span>+'+(i+1)+'м · '+stamp(a.closeAt)+'</span><span class="'+(a.late?'wake':'sub')+'">'+
     (a.late?'Поздно · ':'')+'через '+delay(a)+'</span>'+
     '<small>'+(a.passT===null?'Срез прохода неизвестен':'Срез прохода '+stamp(a.passT))+
     ' · проверено к '+precise(a.seen)+'</small></li>').join('')+'</ol>';
 }
 function plot(r,m){
   const series=(a,k)=>a.slice(-16).map(x=>H.pct(x,a.at(-1))).concat(m.move.map(x=>x[k]));
   const coin=series(r.c,'coin'),btc=series(r.b,'btc');
   const top=Math.max(.01,...coin.map(Math.abs),...btc.map(Math.abs));
   const x=i=>12+24*i,y=v=>92-v/top*76;
   const path=(values,color)=>'<polyline fill="none" stroke="'+color+'" stroke-width="2.5" stroke-linejoin="round" points="'+values.map((v,i)=>x(i)+','+y(v)).join(' ')+'"/>';
   const ready=x(15+(r.seen-r.T)/60000);
   const markers=m.points.map((a,i)=>a.late?
     '<circle cx="'+x(16+i)+'" cy="'+y(coin[16+i])+'" r="4" fill="#ffc36c" stroke="#111924">'+
     '<title>+'+(i+1)+'м · проверено к '+precise(a.seen)+'</title></circle>':'').join('');
   const vol=r.v.slice(-16).concat(r.after.map(y=>y.volume)),max=Math.max(...vol,1);
   const columns=vol.map((v,i)=>{
     const h=40*v/max;
     return '<rect x="'+(x(i)-7)+'" y="'+(229-h)+'" width="14" height="'+h+'" fill="'+(i===15?'#62e1bc':i<15?'#526684':'#608bbb')+'"><title>'+turnover(v)+' USDT</title></rect>';
   }).join('');
   return '<svg viewBox="0 0 504 260" role="img" aria-label="Изменения цены монеты и BTC относительно закрытия выбранной минуты">'+
    '<rect x="372" y="5" width="120" height="228" fill="#162839"/>'+
    '<path d="M12 92H492M372 5V178" stroke="#72839a" stroke-dasharray="4 4"/>'+
    '<path d="M'+ready+' 5V178" stroke="#ffc36c"/>'+
    path(btc,'#8db6ff')+path(coin,'#62e1bc')+columns+markers+
    '<g fill="#b3c1d5" font-size="12"><text x="490" y="14" text-anchor="end">+'+fmt(top,3)+'%</text><text x="490" y="181" text-anchor="end">−'+fmt(top,3)+'%</text></g>'+
    '<g fill="#b3c1d5" font-size="13"><text x="12" y="251">−15м</text><text x="372" y="251" text-anchor="middle">Срез</text><text x="492" y="251" text-anchor="end">+5м</text></g></svg>';
 }
 function show(){
   const rows=(archive||journal).rows;
   const r=rows.find(row=>H.key(row)===focusKey)||rows[0];
   $('eventInfo').innerHTML='';
   if(!r)return;
   const m=H.facts(r),symbol=r.symbol.slice(0,-4);
   const tail=m.move.at(-1);
   const info=r.issue==='gap'?'В окне нет общей свечи. Наблюдение неполное.':r.issue==='revised'?'Свечи изменились, сравнение остановлено.':r.after.length<5?'Продолжение появится при следующих проходах.':'Пять минут собраны.';
   const when=r.after.length?'+'+r.after.length+'м':'Срез';
   const diff=tail?tail.coin-tail.btc:0;
   const end=tail?'<span class="yes">'+symbol+' '+signed(tail.coin)+'</span> · <span class="blue">BTC '+signed(tail.btc)+'</span> · разница '+(diff>0?'+':'')+fmt(diff)+' п.п.':'Пока нет новых свечей';
   const link='<a target="_blank" rel="noopener noreferrer" href="https://digash.live/app/coins-view/BINANCE_FUTURES/'+encodeURIComponent(r.symbol)+'">'+symbol+' ↗</a>';
   $('eventInfo').innerHTML='<div class="eventGrid"><div><div class="line">'+link+'<span>'+waveLabel(m)+'</span></div>'+
    '<div class="sub">'+stamp(r.T)+' · Киев</div><div>Проверка в '+kyivStamp(r.seen)+' · прошло '+fmt((r.seen-r.T)/1000,1)+' с</div>'+
    '<p>Закрытие '+price(m.close)+' USDT<br>1м · '+turnover(m.q)+' USDT · '+fmt(m.r1,1)+'×<br>5м · '+turnover(m.q5)+' USDT · '+fmt(m.r5,1)+'×</p>'+
    '<p>Связь с BTC · 15м / 1ч / лаг<br>'+[m.fast,m.hour,m.lag].map(v=>fmt(v)).join(' / ')+btcNote(m,r.p)+'<br>Спред при проверке · '+spreadLabel(r.spread,r.p.sp)+'</p>'+
    '<div class="sub">Пороги М1 и М5 · '+turnover(r.p.q)+' / '+fmt(r.p.m,1)+'× · '+turnover(r.p.q5)+' / '+fmt(r.p.m5,1)+'×</div>'+
    '<div class="sub">'+(r.weakOnly?'|BTC| &lt; '+fmt(r.p.f)+' / '+fmt(r.p.h):'Без отбора BTC')+' · '+(r.liquidOnly?'Спред ≤ '+fmt(r.p.sp,3)+'%':'Без отбора спреда')+'</div>'+
    '<b>'+status(r,m)+'</b>'+availability(m)+'<div class="sub">'+info+
      (r.issue?(r.issueSeen?' Обнаружено к '+precise(r.issueSeen):' Время обнаружения неизвестно.'):'')+'</div></div>'+
    '<div><div><span class="yes">'+symbol+'</span> · <span class="blue">BTC</span> · <span class="wake">│ Проверка среза</span> <span class="wake">● Поздняя точка</span></div>'+
    plot(r,m)+'<div>'+when+' · '+end+'</div><small>Обе линии в процентах от своего закрытия на срезе. Столбики показывают оборот монеты. Отмечаем задержку от минуты после закрытия свечи. Время проверки — конец прохода, отдельная пара могла прийти раньше.</small>'+timeline(m)+'</div></div>';
 }
 function render(){
   const rows=(archive||journal).rows;
   set('eventCount',rows.length);
   set('storageNote',archive?'Открыта копия JSON. Новые наблюдения остаются в основной истории.':warning||'Последние 120 наблюдений в этом браузере. Для переноса скачай JSON.');
   $('ownLog').hidden=!archive;
   set('logSource',archive?'Архив JSON':'История радара');
   $('jsonLog').disabled=!!archive||!rows.length;
   $('events').disabled=!rows.length;
   if(focusKey&&!rows.some(x=>H.key(x)===focusKey))focusKey='';
   $('events').innerHTML=rows.length?rows.map(r=>{
     const m=H.facts(r);
     return '<option value="'+H.key(r)+'">'+stamp(r.T)+' · '+r.symbol.slice(0,-4)+' · '+waves[m.wave]+' · '+status(r,m)+'</option>';
   }).join(''):'<option>Пока нет наблюдений</option>';
   if(focusKey)$('events').value=focusKey;
   show();
 }
 $('readLog').onclick=()=>$('logFile').click();
 $('ownLog').onclick=()=>{archive=null;focusKey='';set('loadNote','');render()};
 $('logFile').onchange=async e=>{
   const file=e.target.files[0];e.target.value='';
   if(!file)return;
   try{
     if(file.size>2000000)throw Error('size');
     const temp=H.make(await file.text());
     if(!temp.rows.length)throw Error('empty');
     archive=temp;focusKey='';set('loadNote','');render();
   }catch{set('loadNote','Копия не открыта. Проверь формат, целостность и размер файла до 2 МБ.')}
 };
 $('events').onchange=()=>{focusKey=$('events').value;show()};
 $('newest').onclick=()=>{focusKey='';render()};
 $('jsonLog').onclick=()=>{
   const url=URL.createObjectURL(new Blob([journal.json()],{type:'application/json'}));
   const link=document.createElement('a');link.href=url;link.download='enot-history-'+Date.now()+'.json';link.click();
   setTimeout(()=>URL.revokeObjectURL(url),5000);
 };
 render();
 return {journal,record(snap,data,p,weakOnly,liquidOnly){
   if(!journal.take(snap,data,p,weakOnly,liquidOnly))return;
   if(!warning){
     try{
       const next=journal.json();
       if(localStorage.getItem(storageKey)!==raw){
         warning='История изменилась в другой вкладке. Скачай JSON этой вкладки, чтобы сохранить её наблюдения.';
       }else if(next!==raw){
         localStorage.setItem(storageKey,next);raw=next;
       }
     }catch{warning='Запись в браузер недоступна. Для сохранения скачай JSON.'}
   }
   if(!archive)render();
 }};
})();

// Isolated from SCR-008 and manual plans. Never fetches or places orders.
// Browser PAPER-01 only. SQLite fixtures have their own frame and receipt checks.
// scan() visits each contract at most once. A stream hit needs no REST call.
function decisionCoverage({total,attempts,streamed,errors,res,books,now}){
 const quoted=res.filter(([s])=>Radar.quote(books.get(s),now)!==null).length;
 return {total,attempts,streamed,errors,usable:res.length,quoted};
}
function coverageText(c){
 if(!c)return 'охват неизвестен';
 const {total,attempts,errors,usable,quoted}=c;
 const parts=[(quoted===total?'Полный':'Неполный')+' охват · M1 '+usable+' из '+total];
 if(attempts<total)parts.push('вне прохода '+(total-attempts));
 if(errors)parts.push('ошибок загрузки '+errors);
 if(attempts-errors>usable)parts.push('непригодных рядов '+(attempts-errors-usable));
 if(quoted<usable)parts.push('без свежей котировки '+(usable-quoted));
 return parts.join(' · ');
}
function entryQuality(x,end){
 const a=x.entryAudit;
 if(a?.review&&a.review.price!==x.entry)return 'changed';
 if(!a?.first)return 'legacy';
 if(a.first.T!==x.entryAt||a.first.now>=x.entryAt+Radar.MIN)return 'late';
 if(a.review?.T===end)return 'matched';
 return 'unchecked';
}
// Display policy in percentage points only. JSON and Paper.account keep
// the original numbers. Do not claim an exact zero for a tiny residual.
function paperSign(value){
 return Number.isFinite(value)&&Math.abs(value)>=1e-12?Math.sign(value):0;
}
function paperResult(value,unit='%'){
 if(!Number.isFinite(value))return 'нет расчёта';
 const sign=paperSign(value);
 if(!sign)return (value===0?'':'≈')+'0,000'+unit;
 const abs=Math.abs(value);
 let digits=fmt(abs,3);
 if(digits==='0,000'){
   const places=Math.min(12,1-Math.floor(Math.log10(abs)));
   digits=fmt(abs,places).replace(/0+$/,'');
 }
 return (sign>0?'+':'-')+digits+unit;
}
// Neumaier summation for means shown on the page. In particular, don't
// round a small positive or negative observation before combining groups.
function paperSum(){
 let total=0,correction=0;
 return {count:0,get sum(){return total+correction},add(x){
   const next=total+x;
   correction+=Math.abs(total)>=Math.abs(x)?(total-next)+x:(x-next)+total;
   total=next;
   this.count++;
 }};
}

// All four means use exactly the same closed attempts and equal entry notional.
function paperCosts(){
 const gross=paperSum(),fees=paperSum(),slip=paperSum(),net=paperSum();
 return {gross,fees,slip,get count(){return net.count},get sum(){return net.sum},
   positive:0,flips:0,add(row){
     gross.add(row.gross);fees.add(row.fees);slip.add(row.slip);net.add(row.net);
     if(paperSign(row.gross)>0){
       this.positive++;
       if(paperSign(row.net)<0)this.flips++;
     }
   }};
}
function costLine(group){
 const n=group.count;
 if(!n)return 'Средние расходы и результат — нет закрытых попыток';
 const charge=s=>paperResult(s.sum/n).replace(/^\+/,'');
 return 'Среднее по закрытым попыткам (n = '+n+') · до расходов '+paperResult(group.gross.sum/n)+
   ' · комиссия '+charge(group.fees)+' · модельное проскальзывание '+charge(group.slip)+
   ' · после расходов '+paperResult(group.sum/n)+
   ' · из плюса в минус '+group.flips+' из '+n+' · в плюсе до расходов '+group.positive;
}

// Use the coverage of the original decision. Settlement and the next decision
// share a scan, whose end time is an upper bound on when we knew the exit.
function paperCohorts(log,overall){
 const groups={matched:null,changed:null,late:null,unchecked:null,legacy:null};
 for(const [i,row] of log.entries()){
   if(row.status!=='closed')continue;
   const next=log[i+1],kind=entryQuality(row,next?.T);
   const group=groups[kind]??=Object.assign(paperCosts(),{cells:{}});
   const c=row.coverage;
   const coverage=!c?'unknown':c.quoted===c.total?'full':'partial';
   const timing=!Number.isFinite(next?.now)?'unknown':next.now<row.exitAt+Radar.MIN?'timely':'late';
   const line=group.cells[coverage]??={};
   const cell=line[timing]??=paperSum();
   cell.add(row.net);
   group.add(row);
   overall?.add(row);
 }
 return Object.entries(groups).filter(([,group])=>group);
}
function validPaperHistory(db,clock){
 const M=60000,limit=clock+90000;
 const count=x=>Number.isSafeInteger(x)&&x>=0;
 const minute=t=>count(t)&&t%M===0&&t<=limit;
 const positive=x=>Number.isFinite(x)&&x>0;
 const exact=(obj,names)=>Object.keys(obj).length===names.length&&names.every(k=>Object.hasOwn(obj,k));
 if(!db||db.v!==1||!Array.isArray(db.log)||!minute(db.last))return false;
 // V1 without a cost tag was written with the original 5bp + 2bp per side.
 if(Object.hasOwn(db,'costRule')&&db.costRule!==Paper.costRule)return false;
 if(Object.keys(db).some(k=>!['v','log','last','costRule','disputed'].includes(k)))return false;
 const tail=db.log.at(-1);
 if(Object.hasOwn(db,'disputed')&&(db.disputed!==true||!Paper.open(tail)||tail.T>=db.last))return false;
 if(!db.log.length)return db.last===0;
 for(const [i,x] of db.log.entries()){
   const next=db.log[i+1],end=next?.T??db.last;
   if(!x||!minute(x.T)||x.T===0||x.T>db.last||!Number.isFinite(x.now)||
      x.now<x.T||x.now>limit||next&&end<=x.T)return false;
   const keys=['T','now','status'];
   if(Object.hasOwn(x,'coverage')){
     const c=x.coverage;
     if(!c||!exact(c,['total','attempts','streamed','errors','usable','quoted'])||
        !Object.values(c).every(count)||!c.total||c.attempts>c.total||
        c.usable>c.attempts-c.errors||c.streamed>c.usable||c.quoted>c.usable)return false;
     if(x.status!=='stale'&&(c.usable!==x.checked||c.quoted<x.eligible||
        c.quoted>x.checked-(x.quoteConflicts??0)||x.seriesConflicts))return false;
     keys.push('coverage');
   }
   if(x.status==='stale'){
     if(!exact(x,keys)||x.now<x.T+M||(!next&&db.last!==x.T))return false;
     continue;
   }
   if(x.now>=x.T+M||x.historical!==false||!count(x.checked)||!count(x.eligible)||x.checked<x.eligible)return false;
   keys.push('historical','checked','eligible');
   if('seriesConflicts' in x||'quoteConflicts' in x){
     if(!count(x.seriesConflicts)||!count(x.quoteConflicts)||x.quoteConflicts>x.checked-x.eligible)return false;
     keys.push('seriesConflicts','quoteConflicts');
   }
   if(x.status==='skip'){
     if(!exact(x,keys)||x.eligible!==0||(!next&&db.last!==x.T))return false;
     continue;
   }
   keys.push('symbol','side','spread','score','band','drift','q15','entryAt','exitAt');
   if(!Paper.valid(x.symbol)||x.eligible===0||![1,-1].includes(x.side)||
      !Number.isFinite(x.drift)||x.drift*x.side<=0||![x.score,x.band,x.q15].every(positive)||
      !Number.isFinite(x.spread)||x.spread<0||x.spread>.05||
      x.entryAt!==x.T+2*M||x.exitAt!==x.T+5*M)return false;
   if(Object.hasOwn(x,'entryAudit')){
     const a=x.entryAudit;
     const inWindow=s=>minute(s.T)&&s.T>=x.entryAt&&s.T<x.entryAt+Radar.N*M&&s.T<=end&&
       count(s.now)&&s.now>=s.T&&s.now<=Math.min(limit,s.T+90000);
     if(!positive(x.entry)||!a||typeof a!=='object'||
        !exact(a,'review' in a?['first','review']:['first']))return false;
     const f=a.first,r=a.review;
     if(f===null){
       if(!r)return false;
     }else if(!f||!exact(f,['T','now','source'])||!inWindow(f)||
       !['rest','stream','carried'].includes(f.source)||
       f.source==='stream'&&f.T!==x.entryAt||f.source==='carried'&&f.T===x.entryAt)return false;
     if('review' in a&&(!r||!exact(r,['T','now','price'])||!positive(r.price)||
        !inWindow(r)||r.T<=(f?.T??x.entryAt)))return false;
     // Any usable in-window row at or after exit would settle the attempt immediately.
     const last=(r??f).T;
     if(last>=x.exitAt&&(x.status!=='closed'||last!==end||(r??f).now!==next?.now))return false;
     keys.push('entryAudit');
   }
   // A finished attempt and its next decision are always written in one scan.
   if(x.status==='planned'){
     if(next||end>=x.entryAt+95*M)return false;
   }else if(x.status==='gap'){
     const entered=Object.hasOwn(x,'entry');
     if(!next||end<(entered?x.exitAt:x.entryAt)+95*M||entered&&!positive(x.entry))return false;
     if(entered)keys.push('entry');
   }else{
     if(!positive(x.entry)||end<x.entryAt||end>=x.exitAt+95*M)return false;
     keys.push('entry');
     if(x.status==='entered'){
       if(next)return false;
     }else if(x.status==='closed'){
       if(!next||end<x.exitAt||!positive(x.exit))return false;
       keys.push('exit');
       if(Object.hasOwn(x,'exitAudit')){
         const a=x.exitAudit,c=next.coverage;
         if(!a||typeof a!=='object'||!exact(a,'review' in a?['source','review']:['source'])||
            ![null,'rest','stream','carried'].includes(a.source)||
            (a.source===null&&!a.review)||(a.source==='stream'&&end!==x.exitAt)||
            (a.source==='carried'&&end===x.exitAt))return false;
         if(c&&a.source&&(a.source==='rest'?c.usable<=c.streamed:!c.streamed))return false;
         if('review' in a){
           const r=a.review;
           if(!r||!exact(r,['T','now','price'])||!positive(r.price)||
              !Number.isFinite(Paper.account(x.side,x.entry,r.price).net)||
              !minute(r.T)||r.T<=end||r.T>db.last||r.T>=x.exitAt+Radar.N*M||
              !count(r.now)||r.now<r.T||r.now<=next.now||r.now>Math.min(limit,r.T+90000))return false;
           // An open plan can consume a scan without appending a decision.
           let j=i+1;
           while(db.log[j+1]?.T<=r.T)j++;
           const scan=db.log[j];
           if(scan.T===r.T){
             if(scan.now!==r.now||scan.coverage&&scan.coverage.usable<=scan.coverage.streamed)return false;
           }else if(!scan.symbol)return false;
         }
         keys.push('exitAudit');
       }
       for(const [name,value] of Object.entries(Paper.account(x.side,x.entry,x.exit))){
         if(!Number.isFinite(value)||x[name]!==value)return false;
         keys.push(name);
       }
     }else return false;
   }
   if(!exact(x,keys))return false;
 }
 return true;
}

// Compare two validated snapshots only. There is no parent identifier in v1.
// In particular a scan can advance last without appending a decision.
function comparePaperCopies(a,b){
 function same(x,y){
   if(x===y)return true;
   if(!x||!y||typeof x!=='object'||typeof y!=='object')return false;
   const keys=Object.keys(x);
   return keys.length===Object.keys(y).length&&keys.every(k=>Object.hasOwn(y,k)&&same(x[k],y[k]));
 }
 if(same(a,b))return {kind:'equal'};
 const [prev,next,lead]=a.last>b.last?[b,a,'A']:[a,b,'B'];
 const cutoff=prev.last;
 let untimed=false;
 const conflict=(reason,index)=>({kind:'different',reason,index});
 if(prev.costRule&&!next.costRule)return conflict('исчезло правило расчёта расходов');
 const later=r=>r&&r.T>cutoff;
 function review(old,now,original){
   return same(old,now)||later(now)&&(!old||old.price===original);
 }
 function follows(x,y){
   if(same(x,y))return '';
   if(!y||x.T!==y.T)return 'отсутствует прежний срез';
   if(x.status==='closed'){
     // Only the independent exit review can be appended to a settled row.
     const {exitAudit:u,...left}=x,{exitAudit:v,...right}=y;
     if(!same(left,right))return 'изменена закрытая попытка';
     if(!v||v.source!==(u?u.source:null)||!review(u?.review,v.review,x.exit))
       return 'изменились источник или сверка выхода';
     return '';
   }
   if(!Paper.open(x))return 'изменена завершённая запись';
   const {entry,entryAudit:u,status,...plan}=x;
   const {entry:price,entryAudit:v,status:stage,exit,exitAudit,gross,fees,slip,net,...updated}=y;
   if(!same(plan,updated))return 'изменены условия плана или охват';
   if(!['planned','entered','closed','gap'].includes(stage)||entry!==undefined&&entry!==price)
     return 'исчезла или изменилась цена входа';
   if(entry===undefined&&price!==undefined){
     if(v?.first&&!later(v.first))return 'новый вход датирован прежним срезом';
     if(!v?.first&&x.entryAt<=cutoff)untimed=true;
   }else if(!same(u?.first??null,v?.first??null))return 'изменено первое чтение входа';
   if(!review(u?.review,v?.review,entry))return 'изменена сверка входа';
   return '';
 }
 for(let i=0;i<prev.log.length;i++){
   const reason=follows(prev.log[i],next.log[i]);
   if(reason)return conflict(reason,i);
 }
 if(next.log.length>prev.log.length&&next.log[prev.log.length].T<=cutoff)
   return conflict('дополнительное решение датировано прежним срезом',prev.log.length);
 if(cutoff===next.last)return conflict('при одинаковом времени среза содержимое различается');
 return {kind:untimed?'unknown':'compatible',lead};
}

// Transport metadata belongs to the copy only. Never unwrap localStorage.
function portablePaper(journal,scope,gap_warning){
 return {kind:'enot-paper-copy',v:1,training_eligible:false,origin:'unverified',
   completeness:'unverified',scope,gap_warning,journal};
}
function readPaperCopy(raw,clock){
 const value=JSON.parse(raw);
 // Native compact exports only. Reject ambiguous duplicate JSON keys.
 if(JSON.stringify(value)!==raw)throw Error();
 if(validPaperHistory(value,clock))return {db:value,note:'v1 без отметки · допуска к обучению нет'};
 const {journal,scope,gap_warning}=value;
 const scopes={journal:'журнал',session:'только новая сессия',unsaved:'есть несохранённые записи',conflict:'конфликт вкладок'};
 if(typeof scope!=='string'||!Object.hasOwn(scopes,scope)||typeof gap_warning!=='boolean'||
    !validPaperHistory(journal,clock))throw Error();
 const expected=portablePaper(journal,scope,gap_warning);
 if(Object.keys(value).length!==Object.keys(expected).length||
    Object.keys(expected).some(k=>!Object.hasOwn(value,k)||value[k]!==expected[k]))throw Error();
 return {db:journal,note:'Без обучения · '+scopes[scope]+(gap_warning?' · возможны пропуски':'')};
}

(()=>{
 const inputs=[$('paperCopyA'),$('paperCopyB')],show=text=>set('paperComparison',text);
 let revision=0;
 async function compare(){
   const id=++revision,files=inputs.map(el=>el.files?.[0]);
   if(files.some(f=>!f))return show('Выбери обе выгрузки.');
   show('Проверяю файлы…');
   const copies=[],notes=[],clock=Date.now();
   for(const [i,file] of files.entries()){
     const name=i?'B':'A';
     if(file.size>16*1024*1024)return show('Файл '+name+' больше 16 МиБ. Сравнение отменено.');
     try{
       const raw=(await file.text()).trim();
       if(id!==revision)return;
       const {db,note}=readPaperCopy(raw,clock);
       copies.push(db);
       notes.push(note);
     }catch{
       if(id===revision)show('Файл '+name+' не прошёл проверку. Нужна исходная выгрузка журнала JSON.');
       return;
     }
   }
   const result=comparePaperCopies(...copies);
   const counts=copies.map((d,i)=>(i?'B':'A')+' · записей '+d.log.length+
     ' · закрыто '+d.log.filter(r=>r.status==='closed').length+
     (d.last?' · последний срез '+kyivStamp(d.last):' · пусто')+' · '+notes[i]);
   let message;
   if(result.kind==='equal')message='Записи совпадают.';
   if(result.kind==='compatible')message='В '+result.lead+' более поздний срез. Сохранённые решения совместимы. Происхождение и полнота не доказаны.';
   if(result.kind==='unknown')message='Недостаточно данных. Нельзя установить время первого чтения входа. Сохрани оба файла.';
   if(result.kind==='different'){
     const i=result.index;
     message='Журналы расходятся. Сохрани оба файла. Причина — '+result.reason+'.';
     if(i!==undefined)message+='\nЗапись №'+(i+1)+' · '+copies.map((d,k)=>
       (k?'B':'A')+' '+(d.log[i]?kyivStamp(d.log[i].T):'нет записи')).join(' · ');
   }
   show([message,...counts,'Файлы не подтверждают происхождение и полноту данных.'].join('\n'));
 }
 for(const input of inputs)input.onchange=compare;
 $('paperClear').onclick=()=>{
   revision++;
   for(const input of inputs)input.value='';
   show('');
 };
})();

// Separate from the strict paper v1 format. A missing explanation never implies
// there was no tie. Only a matching, persisted decision can own a saved summary.
// Count adjacent choices of the same symbol, even if direction changed.
// A gap, a skip or another symbol breaks the chain. No outcomes are removed.
function paperRepeats(log){
 let repeats=0,partial=0,single=0,closed=0,unknown=0,chain=0,longest=0,plans=0;
 const byTime=new Map();
 for(const [i,row] of log.entries()){
   const prior=log[i-1];
   if(row.symbol)plans++;
   if(prior?.status!=='closed'||prior.symbol!==row.symbol){chain=0;continue}
   repeats++;
   longest=Math.max(longest,++chain);
   byTime.set(row.T,chain);
   if(row.status==='closed')closed++;
   if(!row.coverage)unknown++;
   else if(row.coverage.quoted<row.coverage.total){
     partial++;
     if(row.eligible===1)single++;
   }
 }
 const summary=!repeats?'':'Повторный выбор той же пары на срезе закрытия — '+repeats+' из '+plans+
   ' планов · из повторов закрыто '+closed+' · подряд до '+longest+
   ' · неполный охват у '+partial+' повторов, из них с одним кандидатом '+single+
   (unknown?' · охват неизвестен у '+unknown:'')+
   '. В итогах каждая попытка учтена отдельно. Повторы могут зависеть друг от друга.';
 return {byTime,summary};
}
function paperChoices(state,allowStorage,observeStart){
 const key='enot-paper-selection-v1',limit=256;
 let raw=null,warning='';
 const items=new Map();
 const keys=(x,names)=>x&&typeof x==='object'&&Object.keys(x).length===names.length&&names.every(k=>Object.hasOwn(x,k));
 function valid(row,item,prior,atStart=false){
   const fields=['T','now','eligible','ties','top'];
   if(item&&Object.hasOwn(item,'followRank')){
     const c=row?.coverage;
     if(!c||c.attempts>=c.total||c.attempts<=c.streamed||c.usable<=c.streamed||
        (!atStart&&(prior?.status!=='closed'||prior.symbol!==row.symbol||prior.exitAudit?.source!=='rest'))||
        !Number.isSafeInteger(item.followRank)||item.followRank<1||item.followRank>c.total-c.streamed)return false;
     fields.push('followRank');
   }
   if(!row?.symbol||!keys(item,fields)||
      row.T!==item.T||row.now!==item.now||row.eligible!==item.eligible||
      !Number.isSafeInteger(item.ties)||item.ties<1||item.ties>row.eligible||
      !Array.isArray(item.top)||item.top.length!==Math.min(3,row.eligible))return false;
   const symbols=new Set();
   for(const [i,x] of item.top.entries()){
     if(!keys(x,['symbol','side','score','spread'])||!Paper.valid(x.symbol)||symbols.has(x.symbol)||
        ![1,-1].includes(x.side)||!Number.isFinite(x.score)||x.score<=0||x.score>7.5||
        !Number.isFinite(x.spread)||x.spread<0||x.spread>.05||
        (i>0&&Paper.ranking(item.top[i-1],x)>=0)||
        (i<item.ties)!==(x.score===row.score))return false;
     symbols.add(x.symbol);
   }
   return ['symbol','side','score','spread'].every(k=>row[k]===item.top[0][k]);
 }
 const dump=()=>JSON.stringify({rule:Paper.selectionRule,training_eligible:false,records:[...items.values()]});
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const d=JSON.parse(raw),index=new Map(state.log.map((x,i)=>[x.T,i]));
     if(!keys(d,['rule','training_eligible','records'])||d.rule!==Paper.selectionRule||
        d.training_eligible!==false||!Array.isArray(d.records)||d.records.length>limit)throw Error();
     observeStart?.('состав',d.records,(x,row)=>{
       if(row)return valid(row,x,state.log[index.get(x.T)-1],row===state.log[0]);
       return Number.isSafeInteger(x.eligible)&&x.eligible>0&&Array.isArray(x.top)&&
         x.top.length===Math.min(3,x.eligible)&&Paper.valid(x.top[0]?.symbol)&&
         [1,-1].includes(x.top[0].side)&&Number.isFinite(x.top[0].score)&&x.top[0].score>0;
     },true);
     let last=0;
     for(const item of d.records){
       const i=index.get(item.T);
       if(!valid(state.log[i],item,state.log[i-1])||item.T<=last)throw Error();
       items.set(item.T,item);
       last=item.T;
     }
   }
 }catch{
   items.clear();
   warning='Не удалось сверить объяснения с журналом. Старые данные не изменены.';
 }
 function show(){
   $('selectionFile').disabled=items.size===0;
   set('selectionWarning',warning);
 }
 show();
 return {dump,get:t=>items.get(t),
   evicted:t=>items.size===limit&&t<items.keys().next().value,
   saved:()=>!warning&&allowStorage&&localStorage.getItem(key)===raw,
   add(row,item,saved,prior){
   if(!valid(row,item,prior))return;
   items.set(item.T,item);
   if(items.size>limit)items.delete(items.keys().next().value);
   if(!saved||!allowStorage||warning){
     warning=warning||'Новые объяснения доступны только в этой вкладке.';
   }else try{
     if(localStorage.getItem(key)!==raw)throw Error();
     const next=dump();
     localStorage.setItem(key,next);
     raw=next;
   }catch{warning='Объяснения не сохранены. Скачай их до закрытия вкладки.'}
   show();
 },repeatNote(row,n){
   if(!n)return '';
   const rank=items.get(row.T)?.followRank;
   const queue=rank===1?'Запрос сопровождения уже был первым.':
     rank?'Запрос сопровождения перенесён с места '+rank+' на первое.':'';
   const only=rank&&row.coverage.attempts===1?' Единственный запрос альта ушёл на эту пару.':'';
   return '<small class="wake">Повтор №'+n+' на срезе закрытия той же пары. '+queue+only+'</small>';
 },describe(row){
   // The original ledger alone proves this case.
   if(row.eligible===1)return '<small>Единственный кандидат среди проверенных · балл '+fmt(row.score,4)+' · спред '+spreadLabel(row.spread)+'</small>';
   const item=items.get(row.T);
   if(!item)return '<small>Состав отбора не сохранён</small>';
   const why=item.ties>1?'Равных лидеров '+item.ties+' · выбран по тикеру':
     'Выше остальных по баллу среди проверенных';
   const ranking=item.top.map((x,i)=>(i+1)+'. '+x.symbol+' · '+(x.side===1?'рост':'снижение')+
     ' · '+fmt(x.score,4)+' · спред '+spreadLabel(x.spread)).join('<br>');
   return '<details class="pick"><summary>'+why+' · из '+item.eligible+'</summary>'+
     '<small>Первые '+item.top.length+' по баллу<br>'+ranking+
     '<br>Сравниваем до округления. При равенстве сортируем по тикеру по возрастанию.</small></details>';
 }};
}

// Only the final closed minute at selection. The previous 94 closes can
// have different sources. Never attach metadata to strict v1 ledger rows.
function paperPlanEvidence(initial,choices,allowStorage,field){
 const prices=field==='close',limit=128,items=new Map();
 const key=prices?'enot-paper-plan-closes-v1':'enot-paper-plan-sources-v1';
 const controls=prices?'planCloses':'planSources';
 const title=prices?'Цены закрытия M1':'Источники M1';
 let raw=null,warning='';
 const shape=(x,names)=>x&&typeof x==='object'&&!Array.isArray(x)&&
   Object.keys(x).length===names.length&&names.every(k=>Object.hasOwn(x,k));
 const dump=()=>JSON.stringify({version:1,rule:Paper.selectionRule,training_eligible:false,records:[...items.values()]});
 function valid(row,x){
   const c=row?.coverage,pick=choices.get(row?.T);
   if(!c||!pick||!shape(x,['T','now','top'])||row.T!==x.T||row.now!==x.now||
      !Array.isArray(x.top)||x.top.length!==Math.min(2,pick.top.length))return false;
   let count=0;
   for(const [i,p] of x.top.entries()){
     if(!shape(p,['symbol',field])||p.symbol!==pick.top[i].symbol)return false;
     if(prices){
       if(!Radar.candleNumber(p.close))return false;
     }else{
       if(!['stream','rest'].includes(p.source))return false;
       if(p.source==='stream')count++;
     }
   }
   return prices||(count<=c.streamed&&x.top.length-count<=c.usable-c.streamed);
 }
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const db=JSON.parse(raw);
     if(!shape(db,['version','rule','training_eligible','records'])||
        db.version!==1||db.rule!==Paper.selectionRule||db.training_eligible!==false||
        !Array.isArray(db.records)||db.records.length>limit)throw Error();
     const rows=new Map(initial.log.map(x=>[x.T,x]));
     let last=0;
     for(const x of db.records){
       if(!valid(rows.get(x.T),x)||x.T<=last)throw Error();
       items.set(x.T,x);
       last=x.T;
     }
   }
 }catch{
   items.clear();
   warning=title+' не удалось сверить с планом и выбором. Старые данные не изменены. Новые записи доступны только в этой вкладке.';
 }
 function show(){
   $(controls+'File').disabled=!items.size;
   set(controls+'Warning',warning);
 }
 show();
 function add(row,snap,saved,rows){
   const pick=choices.get(row.T);
   if(!pick||row.T!==snap.T||row.now!==snap.now||(!prices&&!snap.streamSymbols))return;
   const x={T:row.T,now:row.now,top:pick.top.slice(0,2).map(({symbol})=>{
     if(prices)return {symbol,close:Radar.lastClose(rows.get(symbol)?.c)};
     return {symbol,source:snap.streamSymbols.has(symbol)?'stream':'rest'};
   })};
   if(!valid(row,x))return;
   items.set(row.T,x);
   if(items.size>limit)items.delete(items.keys().next().value);
   if(!warning)try{
     if(!allowStorage||!saved||!choices.saved()||localStorage.getItem(key)!==raw)throw Error();
     const next=dump();
     localStorage.setItem(key,next);
     raw=next;
   }catch{warning=title+' не сохранены. Скачай их до закрытия вкладки.'}
   show();
 }
 function describe(row){
   const item=items.get(row.T),c=row.coverage;
   const label='Последняя M1 при выборе · ';
   const known=c?.usable>0&&(c.streamed===0||c.streamed===c.usable);
   if(known&&row.eligible===1)return '<small>'+label+row.symbol+(c.streamed?' поток':' REST')+' по охвату</small>';
   if(item)return '<small>'+label+item.top.map(p=>p.symbol+' '+(p.source==='stream'?'поток':'REST')).join(' · ')+'</small>';
   return '<small>'+label+(known?(c.streamed?'поток':'REST')+' для всех по охвату':'источник неизвестен')+'</small>';
 }
 function renderCloses(attempts){
   const lines=attempts.slice(-5).reverse().map(({row})=>{
     const item=items.get(row.T);
     const text=item?item.top.map(p=>p.symbol+' '+p.close).join(' · '):row.symbol+' · цена при выборе неизвестна';
     return kyivStamp(row.T)+' · '+text;
   });
   set('planClosesRecent',lines.join('\n'));
   $('planClosesPanel').hidden=!lines.length;
 }
 return prices?{add,renderCloses,dump,get:t=>items.get(t),
   saved:()=>!warning&&allowStorage&&choices.saved()&&localStorage.getItem(key)===raw}:{add,describe,dump};
}

// A streamed T+1 window carries T forward. Only a fresh REST window
// can supply an independent close for the decision minute.
function paperPlanReview(initial,closes,allowStorage){
 const key='enot-paper-plan-review-v1',items=new Map(),M=Radar.MIN;
 let raw=null,warning='';
 const exact=(x,names)=>x&&typeof x==='object'&&!Array.isArray(x)&&
   Object.keys(x).length===names.length&&names.every(k=>Object.hasOwn(x,k));
 const dump=()=>JSON.stringify({version:1,rule:Paper.selectionRule,training_eligible:false,records:[...items.values()]});
 function valid(r,last){
   if(!exact(r,['T','now','at','seen','top']))return false;
   const plan=closes.get(r.T);
   return plan&&r.now===plan.now&&r.at===r.T+M&&r.at<=last&&
     Number.isSafeInteger(r.seen)&&r.seen>=r.at&&r.seen<=Math.min(r.at+90000,Date.now()+90000)&&
     Array.isArray(r.top)&&r.top.length===plan.top.length&&r.top.every((p,i)=>
       exact(p,['symbol','original','source','price'])&&p.symbol===plan.top[i].symbol&&
       p.original===plan.top[i].close&&(p.source==='rest'?Radar.candleNumber(p.price)>0:
         (p.source==='stream'||p.source==='missing')&&p.price===null));
 }
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const db=JSON.parse(raw);
     if(!exact(db,['version','rule','training_eligible','records'])||db.version!==1||
        db.rule!==Paper.selectionRule||db.training_eligible!==false||!Array.isArray(db.records)||
        db.records.length>128||JSON.stringify(db)!==raw)throw Error();
     let previous=0;
     for(const r of db.records){
       if(!valid(r,initial.last)||r.T<=previous)throw Error();
       items.set(r.T,r);previous=r.T;
     }
   }
 }catch{
   items.clear();
   warning='Не удалось связать сверки T+1 с исходными ценами. Старые данные не изменены. Новые сверки только в этой вкладке.';
 }
 function observe({T,now,streamSymbols},rows,saved){
   let changed=false;
   for(const t of items.keys())if(!closes.get(t)){items.delete(t);changed=true}
   const plan=closes.get(T-M);
   if(plan&&streamSymbols&&rows&&!items.has(plan.T)){
     const top=plan.top.map(({symbol,close})=>{
       const row=rows.get(symbol);
       const source=!row?'missing':streamSymbols.has(symbol)?'stream':'rest';
       const price=source==='rest'?Radar.lastClose(row.c,1):null;
       return {symbol,original:close,source,price};
     });
     const r={T:plan.T,now:plan.now,at:T,seen:now,top};
     if(valid(r,T)){items.set(plan.T,r);changed=true}
   }
   if(!changed||warning)return;
   try{
     if(!saved||!closes.saved()||localStorage.getItem(key)!==raw)throw Error();
     const next=dump();
     localStorage.setItem(key,next);raw=next;
   }catch{warning='Сверки T+1 не сохранены. Скачай их до закрытия вкладки.'}
 }
 function render(attempts,last){
   const lines=attempts.slice(-5).reverse().map(({row})=>{
     const label=kyivStamp(row.T)+' · ',r=items.get(row.T);
     if(!r)return label+(last===row.T&&closes.get(row.T)?'ожидается T+1':'нет записи сверки');
     return label+r.top.map(p=>{
       const tag=p.symbol+' ';
       if(p.source==='missing')return tag+'нет пригодного ряда';
       if(p.source==='stream')return tag+'поток без сверки';
       return tag+(Radar.sameClose(p.original,p.price)?'совпало '+p.price:'расхождение '+p.original+' → '+p.price);
     }).join(' · ')+' · срез обработан '+kyivStamp(r.seen);
   });
   set('planReviewRecent',lines.join('\n'));
   set('planReviewWarning',warning);
   $('planReviewFile').disabled=!items.size;
 }
 return {observe,render,dump};
}


// Shadow comparison only. It never opens a position or changes a decision.
// Attach rank two on the decision scan only. Old ledgers cannot be backfilled.
function paperAlternatives(initial,choices,allowStorage,observeStart){
 const key='enot-paper-alternative-v1',M=Radar.MIN,items=new Map();
 let original=null,evicted=0;
 const version='rank2-close-2-5-v1';
 const scans=new Map(initial.log.map(x=>[x.T,x]));
 const dump=()=>JSON.stringify({version,rule:Paper.selectionRule,cost:Paper.costRule,
   training_eligible:false,records:[...items.values()]});
 let raw=null,warning='';
 const exact=(x,names)=>x&&typeof x==='object'&&Object.keys(x).length===names.length&&
   names.every(k=>Object.hasOwn(x,k));
 function valid(x){
   if(!exact(x,['T','now','leader','symbol','side','entry','exit']))return false;
   const plan=scans.get(x.T);
   if(!plan?.symbol||plan.eligible<2||x.now!==plan.now||x.leader!==plan.symbol||
      !Paper.valid(x.symbol)||x.symbol===x.leader||![1,-1].includes(x.side))return false;
   // Only a full, validated selection window proves that an older record
   // has aged out. A gap inside the window is never evidence of eviction.
   if(!choices.evicted(x.T)){
     const second=choices.get(x.T)?.top[1];
     if(!second||x.symbol!==second.symbol||x.side!==second.side)return false;
   }
   function point(p,at){
     if(!exact(p,['T','now','price','source']))return false;
     const scan=scans.get(p.T),c=scan?.coverage;
     if(scan&&scan.now!==p.now||c&&(p.source==='rest'?c.usable<=c.streamed:!c.streamed))return false;
     return Number.isSafeInteger(p.T)&&p.T%M===0&&
       p.T>=at&&p.T<at+Radar.N*M&&p.T<=initial.last&&Number.isSafeInteger(p.now)&&
       p.now>=p.T&&p.now<=p.T+90000&&p.now<=Date.now()+90000&&
       Number.isFinite(p.price)&&p.price>0&&
       (p.source==='rest'||p.source===(p.T===at?'stream':'carried'));
   }
   if(x.entry===null)return x.exit===null;
   if(!point(x.entry,x.T+2*M))return false;
   if(x.exit===null)return x.entry.T<x.T+5*M;
   return point(x.exit,x.T+5*M)&&x.exit.T>=x.entry.T&&
     (x.entry.T<x.T+5*M||x.exit.T===x.entry.T&&x.exit.now===x.entry.now&&
      x.exit.source===(x.entry.source==='rest'?'rest':x.exit.T===x.T+5*M?'stream':'carried'));
 }
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const db=JSON.parse(raw);
     if(!exact(db,['version','rule','cost','training_eligible','records'])||
        db.version!==version||db.rule!==Paper.selectionRule||db.cost!==Paper.costRule||
        db.training_eligible!==false||!Array.isArray(db.records)||db.records.length>256)throw Error();
     observeStart?.('второй кандидат',db.records,paperSecondIdentity);
     let last=0;
     for(const x of db.records){
       if(!valid(x)||x.T<=last)throw Error();
       last=x.T;
       if(choices.evicted(x.T)){evicted++;continue}
       items.set(x.T,x);
     }
     if(evicted){
       // No write on load. Retain the exact bytes for download in this tab.
       original=raw;
     }
   }
 }catch{
   items.clear();
   original=raw;evicted=0;
   warning='Сравнения не прошли проверку. Исходные данные не перезаписаны.';
 }
 // Separate record so a missing or damaged review cannot invalidate first prices.
 const reviewKey='enot-paper-alt-review-v1',reviews=new Map(),legs=['entry','exit'];
 let reviewRaw=null,reviewWarning='';
 const reviewDump=()=>JSON.stringify({version,training_eligible:false,records:[...reviews.values()].sort((a,b)=>a.T-b.T)});
 const at=(x,k)=>x.T+(k==='entry'?2:5)*M;
 function validReview(r,x){
   if(!x||!exact(r,['T','now','leader','symbol','side','entry','exit'])||
      r.now!==x.now||r.leader!==x.leader||r.symbol!==x.symbol||r.side!==x.side||(!r.entry&&!r.exit))return false;
   for(const k of legs){
     const p=r[k],first=x[k];
     if(p===null)continue;
     if(!first||!exact(p,['first','T','now','price'])||!exact(p.first,['T','now','price','source'])||
        !Object.keys(first).every(name=>p.first[name]===first[name])||
        !Number.isSafeInteger(p.T)||p.T%M||p.T<=first.T||p.T>=at(x,k)+Radar.N*M||p.T>initial.last||
        !Number.isSafeInteger(p.now)||p.now<=first.now||p.now<p.T||p.now>Math.min(p.T+90000,Date.now()+90000)||
        !Number.isFinite(p.price)||p.price<=0)return false;
     const scan=scans.get(p.T),c=scan?.coverage;
     if(scan&&scan.now!==p.now||c&&c.usable<=c.streamed)return false;
     if(x.exit?.T===p.T&&(x.exit.now!==p.now||x.exit.source!=='rest'))return false;
   }
   return !r.entry||!r.exit||r.entry.T!==r.exit.T||r.entry.now===r.exit.now;
 }
 if(allowStorage)try{
   reviewRaw=localStorage.getItem(reviewKey);
   if(reviewRaw!==null){
     const d=JSON.parse(reviewRaw);
     if(!exact(d,['version','training_eligible','records'])||d.version!==version||
        d.training_eligible!==false||!Array.isArray(d.records)||d.records.length>256)throw Error();
     observeStart?.('сверка второго',d.records,paperSecondIdentity);
     let previous=0;
     for(const r of d.records){
       if(!Number.isSafeInteger(r.T)||r.T<=previous)throw Error();
       previous=r.T;
       if(choices.evicted(r.T))continue;
       if(!validReview(r,items.get(r.T)))throw Error();
       reviews.set(r.T,r);
     }
   }
 }catch{
   reviews.clear();
   reviewWarning='Не удалось сверить повторные чтения второй пары. Исходный файл не изменён.';
 }
 function review({T,now,streamSymbols},rows,saved){
   let changed=false;
   for(const t of reviews.keys())if(!items.has(t)){reviews.delete(t);changed=true}
   if(streamSymbols)for(const [t,x] of items){
     if(!x.entry||T<=x.entry.T||T>=at(x,'exit')+Radar.N*M||streamSymbols.has(x.symbol))continue;
     const row=rows.get(x.symbol);
     if(!row)continue;
     const r=reviews.get(t)??{T:t,now:x.now,leader:x.leader,symbol:x.symbol,side:x.side,entry:null,exit:null};
     for(const k of legs){
       const first=x[k],old=r[k];
       if(!first||T<=first.T||now<=first.now||T>=at(x,k)+Radar.N*M)continue;
       const price=row.c[Radar.N-1-(T-at(x,k))/M];
       // First match is sufficient until the first discrepancy. Never erase a discrepancy.
       if(old&&(old.price!==first.price||price===first.price||now<=old.now))continue;
       r[k]={first:{...first},T,now,price};
       reviews.set(t,r);changed=true;
     }
   }
   if(!changed||reviewWarning)return;
   try{
     if(!allowStorage||!saved||warning||!choices.saved()||localStorage.getItem(key)!==raw||
        localStorage.getItem(reviewKey)!==reviewRaw)throw Error();
     const next=reviewDump();
     localStorage.setItem(reviewKey,next);reviewRaw=next;
   }catch{reviewWarning='Новые сверки второй пары только в этой вкладке. Скачай их до закрытия.'}
 }
 // Compare both exits only when the stored readings belong to one pass.
 // Freeze the original entries, even if a later entry review disagrees.
 function jointExits(leader,x,second,diff){
   const first=leader.exitAudit?.review;
   if(!first&&!second)return '';
   const label='\nОба выхода · первые входы · ';
   if(!first||!second||first.T!==second.T||first.now!==second.now){
     return label+'нет общего среза в сохранённых сверках';
   }
   const a=Paper.account(leader.side,leader.entry,first.price).net;
   const b=Paper.account(x.side,x.entry.price,second.price).net;
   const delta=b-a;
   if(!Number.isFinite(delta))return label+'расчёт недоступен';
   const flip=paperSign(diff)*paperSign(delta)<0;
   return label+'разница '+paperResult(delta,' п.п.')+' · проход к '+kyivExact(first.now)+
     (flip?' · знак изменился относительно первых выходов':'');
 }
 function describeReview(x,last,leader,diff){
   const r=reviews.get(x.T);
   let changed=false;
   const notes=legs.map(k=>{
     const p=r?.[k],name=k==='entry'?'вход':'выход';
     if(!x[k])return name+' без первой цены';
     if(!p)return name+(last>=at(x,k)+Radar.N*M?' не сверен, окно истекло':' не сверен');
     const mismatch=p.price!==x[k].price;
     if(mismatch)changed=true;
     return name+(mismatch?' '+x[k].price+' → '+p.price:' совпал')+' к '+kyivExact(p.now);
   });
   let line='\nСверка второй пары · '+notes.join(' · ');
   if(changed&&Number.isFinite(diff)){
     const revised=Paper.account(x.side,r.entry?.price??x.entry.price,r.exit?.price??x.exit.price).net-leader.net;
     line+=' · только второй после сверок, лидер по первым ценам';
     line+=Number.isFinite(revised)?' · пересчёт разницы '+paperResult(revised,' п.п.')+
       (paperSign(revised)*paperSign(diff)<0?' · в этом сценарии знак разницы изменился':''):' · пересчёт недоступен';
   }
   if(Number.isFinite(diff))line+=jointExits(leader,x,r?.exit,diff);
   return {line,changed};
 }
 scans.clear();
 function capture(snap,rows,choice,saved){
   const {T,now,streamSymbols}=snap;
   let changed=false;
   for(const [t,x] of items){
     if(!choices.get(t)){items.delete(t);changed=true;continue}
     if(!streamSymbols||x.exit||T<t+2*M||T>=(x.entry?t+5*M:t+2*M)+Radar.N*M)continue;
     const row=rows.get(x.symbol);
     if(!row)continue;
     const point=at=>({T,now,price:row.c[Radar.N-1-(T-at)/M],
       source:streamSymbols.has(x.symbol)?(T===at?'stream':'carried'):'rest'});
     if(!x.entry){x.entry=point(t+2*M);changed=true}
     if(T>=t+5*M){x.exit=point(t+5*M);changed=true}
   }
   if(choice?.top[1]&&choice===choices.get(T)){
     const {symbol,side}=choice.top[1];
     items.set(T,{T,now,leader:choice.top[0].symbol,symbol,side,entry:null,exit:null});
     changed=true;
   }
   if(!changed||warning)return;
   try{
     if(!allowStorage||!saved||!choices.saved()||localStorage.getItem(key)!==raw)throw Error();
     const next=dump();
     localStorage.setItem(key,next);raw=next;
   }catch{warning='Новые сравнения только в этой вкладке. Скачай JSON до закрытия.'}
 }
 function observe(snap,rows,choice,saved){
   capture(snap,rows,choice,saved);
   review(snap,rows,saved);
 }
 // A timestamp marks the end of a scan, not the arrival of a trade.
 // A known delay is conclusive even if another timestamp is missing.
 function timing(row,x,seen){
   const late=[],unknown=[];
   for(const [label,now,due] of [
     ['вход лидера',row.entryAudit?.first?.now,row.entryAt],
     ['выход лидера',seen,row.exitAt],
     ['вход второго',x.entry.now,row.entryAt],
     ['выход второго',x.exit.now,row.exitAt]
   ]){
     if(!Number.isFinite(now))unknown.push(label);
     else if(now>=due+M)late.push(label);
   }
   const note=(late.length?' · позднее чтение ('+late.join(', ')+')':'')+
     (unknown.length?' · время неизвестно ('+unknown.join(', ')+')':'');
   return {group:late.length?'late':unknown.length?'unknown':'timely',note};
 }
 function timingText(groups){
   const lines=[];
   for(const [key,label] of [['timely','Все четыре вовремя'],['late','Есть задержка'],['unknown','Время неизвестно']]){
     const g=groups[key];
     lines.push(label+' · n = '+g.count+(g.count?' · средняя разница '+paperResult(g.sum/g.count,' п.п.'):''));
   }
   return lines.join('\n');
 }
 function render(attempts,last){
   let disagreements=0;
   let eligible=0,missing=0,waiting=0,unknown=0;
   const groups={timely:paperSum(),late:paperSum(),unknown:paperSum()};
   const differences=paperSum();
   const lines=[];
   for(const {row,end,seen} of attempts){
     if(row.eligible<2)continue;
     eligible++;
     const x=items.get(row.T);
     if(!x){unknown++;continue}
     const prefix=kyivStamp(row.T)+' · '+
       row.symbol+' / '+x.symbol+(x.side>0?' лонг':' шорт')+' · ';
     const expired=(!x.entry&&last>=row.entryAt+Radar.N*M)||(!x.exit&&last>=row.exitAt+Radar.N*M);
     if(row.status==='gap'||expired){
       missing++;
       const leader=row.status==='gap'?'пробел M1 у лидера':'нет полного сравнения';
       const other=x.exit?'обе цены второй пары записаны':x.entry?'нет выхода второй пары':'нет входа второй пары';
       lines.push(prefix+leader+' · '+other+describeReview(x,last).line);continue;
     }
     if(!x.exit||row.status!=='closed'){
       waiting++;lines.push(prefix+'ждём данные'+describeReview(x,last).line);continue;
     }
     const net=Paper.account(x.side,x.entry.price,x.exit.price).net,diff=net-row.net;
     if(!Number.isFinite(diff)){missing++;lines.push(prefix+'ошибка расчёта');continue}
     const {group,note}=timing(row,x,seen);
     const disputed=entryQuality(row,end)==='changed'||row.exitAudit?.review&&row.exitAudit.review.price!==row.exit;
     const check=describeReview(x,last,row,diff);
     if(check.changed)disagreements++;
     differences.add(diff);groups[group].add(diff);
     lines.push(prefix+paperResult(row.net)+' / '+paperResult(net)+' · разница '+paperResult(diff,' п.п.')+
       note+(disputed?' · расхождение у лидера':'')+check.line);
   }
   const full=differences.count;
   const notice=evicted?'Вне окна выбора осталось записей — '+evicted+
     '. Они исключены из сравнения. Исходник доступен до закрытия вкладки.':'';
   set('altReviewWarning',reviewWarning);
   $('altReviewFile').disabled=!reviews.size;
   set('altWarning',[notice,warning].filter(Boolean).join(' '));
   $('altOriginal').hidden=original===null;
   $('altFile').disabled=!items.size;
   set('altSummary','С выбором из двух и более — '+eligible+' · полных сравнений '+full+
     ' · из них поздних '+groups.late.count+' · ждём '+waiting+' · нет наблюдения '+missing+' (для полного сравнения)'+
     ' · без записи сравнения '+unknown+' · один кандидат '+(attempts.length-eligible)+
     ' · полных пар с расхождением у второго '+disagreements+
     (full?' · средняя разница '+paperResult(differences.sum/full,' п.п.'):''));
   set('altTiming',timingText(groups));
   set('altRecent',lines.slice(-5).reverse().join('\n'));
 }
 return {observe,render,dump,reviewDump,original:()=>original};
}

// First available intermediate closes of the leader, never inputs to Paper.step.
// An overlapping window can recover a missed close, not its original read time.
function paperPath(initial,allowStorage){
 const key='enot-paper-path-v1',M=Radar.MIN,limit=128,items=new Map();
 let raw=null,blocked=!allowStorage,warning='',dirty=false;
 const dump=()=>JSON.stringify({version:1,training_eligible:false,records:[...items.values()]});
 const exact=(x,names)=>x&&typeof x==='object'&&!Array.isArray(x)&&
   Object.keys(x).length===names.length&&names.every(k=>Object.hasOwn(x,k));
 function valid(x,row,next,last){
   if(!row?.entry||!exact(x,['T','now','symbol','side','entry','points'])||
      !['T','now','symbol','side','entry'].every(k=>x[k]===row[k])||
      !Array.isArray(x.points)||x.points.length!==2)return false;
   const end=next?.T??last,first=row.entryAudit?.first;
   if(end<row.T+3*M)return false;
   for(const [i,p] of x.points.entries()){
     if(p===null)continue;
     const at=row.T+(3+i)*M;
     if(!exact(p,['at','T','now','price','source'])||p.at!==at||
        !Number.isSafeInteger(p.T)||p.T%M||p.T<at||p.T>=at+Radar.N*M||p.T>end||
        !Number.isSafeInteger(p.now)||p.now<p.T||p.now>Math.min(Date.now()+90000,p.T+90000)||
        !Radar.candleNumber(p.price)||!['rest','stream','carried'].includes(p.source)||
        p.source==='stream'&&p.T!==at||p.source==='carried'&&p.T===at)return false;
     if(first&&(p.T<first.T||p.T===first.T&&(p.now!==first.now||
        (p.source==='rest')!==(first.source==='rest'))))return false;
     if(p.T>=row.exitAt&&(row.status!=='closed'||p.T!==end||p.now!==next?.now||
        row.exitAudit?.source&&(p.source==='rest')!==(row.exitAudit.source==='rest')))return false;
   }
   const [a,b]=x.points;
   return !a||!b||a.T<b.T||a.T===b.T&&a.now===b.now&&(a.source==='rest')===(b.source==='rest');
 }
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const db=JSON.parse(raw);
     if(!exact(db,['version','training_eligible','records'])||db.version!==1||
        db.training_eligible!==false||!Array.isArray(db.records)||db.records.length>limit||
        JSON.stringify(db)!==raw)throw Error();
     const index=new Map(initial.log.map((x,i)=>[x.T,i]));
     let last=0;
     for(const x of db.records){
       const i=index.get(x.T);
       if(!valid(x,initial.log[i],initial.log[i+1],initial.last)||x.T<=last)throw Error();
       items.set(x.T,x);last=x.T;
     }
   }
 }catch{
   blocked=true;items.clear();
   warning='Не удалось сверить путь M1 с журналом. Исходная запись сохранена отдельно в хранилище.';
 }
 function save(saved){
   if(!dirty||blocked||!saved)return;
   try{
     if(localStorage.getItem(key)!==raw){
       blocked=true;warning='Путь M1 изменён другой вкладкой.';return;
     }
     const next=dump();
     localStorage.setItem(key,next);raw=next;dirty=false;
   }catch{ /* Retry after the next successful ledger write. */ }
 }
 function observe(previous,state,snap,rows,saved){
   const i=previous.log.length-1,row=state.log[i];
   if(Paper.open(previous.log[i])&&row.entry&&snap.T>=row.T+3*M&&snap.streamSymbols){
     const {T,now,symbol,side,entry}=row,old=items.get(T);
     const points=old?old.points.slice():[null,null],series=rows.get(symbol);
     let changed=!old;
     if(series)for(const k of [0,1]){
       const at=T+(3+k)*M,back=(snap.T-at)/M;
       if(points[k]||back<0||back>=Radar.N)continue;
       const source=snap.streamSymbols.has(symbol)?(back?'carried':'stream'):'rest';
       points[k]={at,T:snap.T,now:snap.now,price:Radar.lastClose(series.c,back),source};
       changed=true;
     }
     const x={T,now,symbol,side,entry,points};
     if(changed&&valid(x,row,state.log[i+1],state.last)){
       items.set(T,x);
       if(items.size>limit)items.delete(items.keys().next().value);
       dirty=true;
     }
   }
   save(saved);
 }
 function describe({row,end}){
   const points=items.get(row.T)?.points??[null,null];
   const lines=[kyivStamp(row.T)+' · '+row.symbol+(row.side===1?' · лонг':' · шорт')];
   for(const [i,p] of points.entries()){
     const label='T+'+(3+i)+' · ',at=row.T+(3+i)*M;
     if(!p){lines.push(label+(end<at?'ожидание':'нет записи'));continue}
     const origin={rest:'REST',stream:'поток',carried:'перенос из предыдущего ряда'}[p.source];
     lines.push(label+p.price+' · '+origin+' · к '+kyivExact(p.now)+(p.now>=at+M?' · поздно':''));
   }
   if(row.status==='closed'&&points.every(Boolean)){
     const moves=[...points.map(p=>Number(p.price)),row.exit].map(v=>100*row.side*(v/row.entry-1));
     lines.push('Худшее отклонение от входа по закрытиям · '+
       (moves.every(Number.isFinite)?paperResult(Math.min(0,...moves)):'нет расчёта'));
   }else lines.push('Полное отклонение по закрытиям неизвестно');
   return lines.join('\n');
 }
 function render(attempts){
   const entries=attempts.filter(x=>x.row.entry);
   $('pathPanel').hidden=!entries.length;
   $('pathFile').disabled=!items.size;
   set('pathRecent',entries.slice(-5).reverse().map(describe).join('\n\n'));
   set('pathWarning',[warning,dirty?'Новый путь M1 только в этой вкладке. Скачай JSON до закрытия.':''].filter(Boolean).join(' '));
 }
 return {observe,save,render,dump};
}

// Independent observations for PAPER-01. A new quote cannot price an older pass.
function paperQuotes(initial,allowStorage,observeStart,ledger){
 const key='enot-paper-quotes-v1',rule='bid-ask-5bp-each-v1',M=Radar.MIN,limit=256;
 const items=new Map(),names={missing:'нет котировки',conflict:'конфликт котировок',
   invalid:'неверные данные',missed:'проход пропущен',late:'поздний проход',
   stale:'старше 5 с',before:'до закрытия',future:'позже прохода',observed:'наблюдалась'};
 let raw=null,warning='',blocked=!allowStorage,dirty=false;
 const dump=()=>JSON.stringify({rule,training_eligible:false,records:[...items.values()]});
 const keys=(x,k)=>x&&typeof x==='object'&&Object.keys(x).length===k.length&&k.every(n=>Object.hasOwn(x,n));
 const validBook=q=>Number.isSafeInteger(q.time)&&q.time>0&&
   Number.isFinite(q.bid)&&q.bid>0&&Number.isFinite(q.ask)&&q.ask>=q.bid;
 function status(at,end,q){
   if(end>=at+M)return 'late';
   if(q.time>end)return 'future';
   if(end-q.time>5000)return 'stale';
   return q.time<at?'before':'observed';
 }
 function record(at,symbol,{T,now,books}){
   const result={at,T,now,book:null};
   if(T!==at)return {...result,state:'missed'};
   const b=books?.get(symbol);
   if(b===undefined||b===null)return {...result,state:b===null?'conflict':'missing'};
   // Equal rounded prices can hide a crossed book. Keep the v1 format
   // and its decimal-only string policy, but reject the raw pair first.
   if(!Radar.orderedBook(b))return {...result,state:'invalid'};
   const number=v=>typeof v==='number'||typeof v==='string'&&/^\d+(\.\d+)?$/.test(v)?Number(v):NaN;
   const book={bid:number(b.bidPrice),ask:number(b.askPrice),time:b.time};
   if(!validBook(book))return {...result,state:'invalid'};
   return {...result,book,state:status(at,now,book)};
 }
 function validLeg(p,at,end){
   if(p===null)return true;
   if(!keys(p,['at','T','now','book','state'])||p.at!==at||!Number.isSafeInteger(p.T)||
      p.T%M||p.T<at||p.T>end||!Number.isSafeInteger(p.now)||p.now<p.T||
      p.now>Math.min(p.T+90000,Date.now()+90000))return false;
   if(p.T>at)return p.book===null&&p.state==='missed';
   if(p.book===null)return ['missing','conflict','invalid'].includes(p.state);
   return keys(p.book,['bid','ask','time'])&&validBook(p.book)&&p.state===status(at,p.now,p.book);
 }
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const data=JSON.parse(raw);
     if(!keys(data,['rule','training_eligible','records'])||data.rule!==rule||
        data.training_eligible!==false||!Array.isArray(data.records)||data.records.length>limit)throw Error();
     observeStart?.('котировки',data.records,paperLegIdentity);
     const plans=new Map(initial.log.map((row,i)=>[row.T,{row,next:initial.log[i+1]}]));
     let last=0;
     for(const x of data.records){
       if(!keys(x,['T','now','symbol','side','entry','exit'])||x.T<=last)throw Error();
       const {row,next}=plans.get(x.T)??{},end=next?.T??initial.last;
       if(!row?.symbol||row.now!==x.now||row.symbol!==x.symbol||row.side!==x.side||
          !validLeg(x.entry,row.entryAt,end)||!validLeg(x.exit,row.exitAt,end))throw Error();
       for(const p of [x.entry,x.exit]){
         if(!p)continue;
         const first=row.entryAudit?.first;
         if((next?.T===p.T&&next.now!==p.now)||(first?.T===p.T&&first.now!==p.now))throw Error();
       }
       if(x.entry&&x.exit&&(x.entry.T>x.exit.T||
          (x.entry.T===x.exit.T&&x.entry.now!==x.exit.now)))throw Error();
       last=x.T;items.set(last,x);
     }
   }
 }catch{
   items.clear();blocked=true;
   warning='Котировки не прошли проверку. Исходная запись сохранена.';
 }
 function beforeClose(e){
   e.preventDefault();
   e.returnValue=true;
 }
 function conflict(){
   blocked=true;
   warning='Сохранённый журнал или котировки изменились в другой вкладке. Повтор записи заблокирован.';
 }
 // Retry only the original observations in memory, never a new bookTicker.
 function save(){
   if(!dirty||blocked||!ledger.ready())return;
   try{
     const next=dump();
     if(!ledger.matches()||localStorage.getItem(key)!==raw)return conflict();
     const previous=raw;
     localStorage.setItem(key,next);
     raw=next;
     const stored=localStorage.getItem(key);
     if(stored!==next){
       if(stored!==previous)return conflict();
       raw=previous;
       return;
     }
     dirty=false;
     globalThis.removeEventListener?.('beforeunload',beforeClose);
   }catch{ /* Keep the original snapshots pending until the next successful save. */ }
 }
 function observe(previous,decision,snap){
   const plan=previous.log.at(-1);
   const x=Paper.open(plan)&&items.get(plan.T);
   let changed=false;
   if(x)for(const k of ['entry','exit']){
     const at=plan[k+'At'];
     // If storage missed an earlier write, leave it unknown even after restart.
     if(!x[k]&&previous.last<at&&at<=snap.T){
       x[k]=record(at,plan.symbol,snap);
       changed=true;
     }
   }
   if(decision?.status==='planned'&&decision.T===snap.T){
     const {T,now,symbol,side}=decision;
     items.set(T,{T,now,symbol,side,entry:null,exit:null});
     if(items.size>limit)items.delete(items.keys().next().value);
     changed=true;
   }
   if(changed)dirty=true;
   save();
   if(dirty)globalThis.addEventListener?.('beforeunload',beforeClose);
 }
 function result(x){
   if(x.entry?.state!=='observed'||x.exit?.state!=='observed')return null;
   const a=x.entry.book,b=x.exit.book;
   const ratio=x.side===1?b.bid/a.ask:b.ask/a.bid;
   const net=100*x.side*(ratio-1)-.05*(1+ratio);
   return Number.isFinite(net)&&ratio>0?net:null;
 }
 function detail(p,at,last){
   if(!p)return last<at?'ожидание':'нет записи';
   const book=p.book;
   return names[p.state]+(book?' · '+book.bid+' / '+book.ask+' · метка '+(book.time-at)+' мс':'')+
     ' · проход +'+(p.now-at)+' мс';
 }
 function render(attempts,last){
   const counts=new Map(),lines=[];
   // Equal notional per closed attempt. Pair before averaging, including
   // older ledger rows whose separate quote records have been evicted.
   const all=paperSum(),paired=paperSum(),books=paperSum(),delta=paperSum(),other=paperSum();
   for(const {row} of attempts){
     const x=items.get(row.T),net=x?result(x):null;
     if(row.status==='closed'){
       all.add(row.net);
       if(net!==null){
         paired.add(row.net);
         books.add(net);
         delta.add(net-row.net);
       }else{
         other.add(row.net);
         const reasons=new Set(!x?['без записи']:[x.entry,x.exit].map(p=>p?names[p.state]:'без записи'));
         reasons.delete(names.observed);
         if(!reasons.size)reasons.add('ошибка расчёта');
         for(const reason of reasons)counts.set(reason,(counts.get(reason)??0)+1);
       }
     }
     if(!x)continue;
     const label=row.symbol+(row.side===1?' · лонг':' · шорт')+' · '+kyivStamp(row.T);
     const summary=net===null?'нет расчёта':paperResult(net)+' по bid/ask';
     const note=row.status==='gap'?'пробел M1, итог попытки неизвестен · ':
       row.status!=='closed'?'пока нет итога M1 · ':'';
     lines.push(label+' · '+note+summary+(row.status==='closed'?' · по M1 '+paperResult(row.net):'')+
       '\nВход · '+detail(x.entry,row.entryAt,last)+'\nВыход · '+detail(x.exit,row.exitAt,last));
   }
   $('quoteRetry').hidden=!dirty||blocked||!ledger.ready();
   set('quoteWarning',[warning,dirty?'Новые котировки только в этой вкладке. Скачай JSON до закрытия.':''].filter(Boolean).join(' '));
   set('quoteSummary','Сравнимы '+paired.count+' из '+all.count+' закрытых · без сравнения '+other.count+
     [...counts].map(([reason,n])=>' · '+reason+' '+n).join(''));
   const mean=(group,unit='%')=>group.count?paperResult(group.sum/group.count,unit):'нет расчёта';
   const pairLine=paired.count?'M1 '+mean(paired)+' · bid/ask '+mean(books)+
     ' · средняя разность (bid/ask − M1) '+mean(delta,' п.п.'):'нет расчёта';
   set('quoteMeans',[
     'Сопоставимые (n = '+paired.count+') · '+pairLine,
     'Остальные закрытые (n = '+other.count+') · M1 '+mean(other),
     'Все закрытые (n = '+all.count+') · M1 '+mean(all)
   ].join('\n'));
   set('quoteRecent',lines.slice(-5).reverse().join('\n\n'));
   $('quoteFile').disabled=!items.size;
 }
 return {observe,render,dump,save};
}

// Optional diagnostics, never an input to the ledger, ranking or outcomes.
function paperExclusions(state,allowStorage,observeStart){
 const key='enot-paper-exclusions-v1',limit=128;
 const labels={conflict:'конфликт котировок',turnover:'низкий оборот за 15 мин',
   motion:'движение не прошло отбор',direction:'нет направления',
   quote:'нет пригодной котировки',spread:'спред выше 0,05%'};
 const keys=(obj,names)=>obj&&typeof obj==='object'&&!Array.isArray(obj)&&
   Object.keys(obj).length===names.length&&names.every(k=>Object.hasOwn(obj,k));
 const records=new Map();
 let raw=null,warning='',blocked=!allowStorage,dirty=false;
 const dump=()=>JSON.stringify({rule:Paper.selectionRule,training_eligible:false,records:[...records.values()]});
 function valid(row,item){
   if(!row||row.status==='stale'||!keys(item,['T','now','symbol','checked','eligible','counts'])||
      row.T!==item.T||row.now!==item.now||(row.symbol??null)!==item.symbol||
      row.checked!==item.checked||row.eligible!==item.eligible)return false;
   const c=item.counts;
   if(!keys(c,Object.keys(labels))||c.conflict!==(row.quoteConflicts??0))return false;
   let remaining=row.checked-row.eligible;
   for(const n of Object.values(c)){
     if(!Number.isSafeInteger(n)||n<0||n>remaining)return false;
     remaining-=n;
   }
   const coverage=row.coverage;
   return remaining===0&&(!coverage||(c.quote+c.conflict<=row.checked-coverage.quoted&&
     c.spread<=coverage.quoted-row.eligible));
 }
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const d=JSON.parse(raw);
     if(!keys(d,['rule','training_eligible','records'])||d.rule!==Paper.selectionRule||
        d.training_eligible!==false||!Array.isArray(d.records)||d.records.length>limit)throw Error();
     observeStart?.('исключения',d.records,(x,row)=>row?valid(row,x):
       Number.isSafeInteger(x.checked)&&Number.isSafeInteger(x.eligible)&&x.checked>=x.eligible&&
       x.eligible>=0&&(x.eligible?Paper.valid(x.symbol):x.symbol===null)&&keys(x.counts,Object.keys(labels)));
     const index=new Map(state.log.map(row=>[row.T,row]));
     let last=0;
     for(const item of d.records){
       if(!valid(index.get(item.T),item)||item.T<=last)throw Error();
       records.set(item.T,item);
       last=item.T;
     }
   }
 }catch{
   blocked=true;
   records.clear();
   warning='Сводка исключений не прошла проверку. Исходная запись сохранена без изменений.';
 }
 function save(saved){
   if(!dirty||!saved||blocked)return;
   try{
     if(localStorage.getItem(key)!==raw){
       blocked=true;
       warning='Сводка исключений изменена в другой вкладке.';
       return;
     }
     const next=dump();
     localStorage.setItem(key,next);
     raw=next;
     dirty=false;
   }catch{ /* Keep the unsaved window available for download and retry. */ }
 }
 function describe(row){
   const item=records.get(row.T),n=row.checked-row.eligible;
   const title=kyivStamp(row.T)+' · '+(row.symbol?'план '+row.symbol:'пропуск')+
     ' · исключено '+n+' из '+row.checked;
   if(!n)return title;
   if(!item)return title+' · причины не записаны';
   return title+' · '+Object.entries(labels).filter(([k])=>item.counts[k])
     .map(([k,name])=>name+' — '+item.counts[k]).join(', ');
 }
 return {dump,save,add(row,evidence,saved){
   if(!evidence)return;
   const {T,now,checked,eligible}=row;
   const item={T,now,checked,eligible,symbol:row.symbol??null,counts:evidence.counts};
   if(!valid(row,item)){
     warning='Не удалось сопоставить причины с решением.';
     return;
   }
   records.set(T,item);
   if(records.size>limit)records.delete(records.keys().next().value);
   dirty=true;
   save(saved);
 },render(log){
   const recent=[];
   for(let i=log.length-1;i>=0&&recent.length<5;i--){
     if(log[i].status!=='stale')recent.push(describe(log[i]));
   }
   set('exclusionRecent',recent.join('\n')||'Нет решений с проверкой пар.');
   set('exclusionWarning',[warning,dirty?'Новые причины только в этой вкладке. Скачай сводку до перезагрузки.':''].filter(Boolean).join(' '));
   $('exclusionFile').disabled=!records.size;
 }};
}

// Only accepted passes with a directly observed failure. No conclusion from silence.
function paperMissLabel(code){
 if(Number.isInteger(code)&&code>=400&&code<=599)return 'ошибка запроса HTTP '+code;
 const labels={absent:'нет в списке контрактов',invalid:'непригодный ряд M1',error:'ошибка запроса',
   timeout:'не хватило времени на запрос',budget:'нет доступных запросов'};
 return typeof code==='string'&&Object.hasOwn(labels,code)?labels[code]:null;
}

function paperTrackingLog(state,allowStorage,observeStart){
 const key='enot-paper-tracking-v1',cap=32,items=new Map(),M=Radar.MIN,N=Radar.N;
 let raw=null,blocked=!allowStorage,warning='',dirty=false;
 const dump=()=>JSON.stringify({v:1,training_eligible:false,records:[...items.values()]});
 const keys=(x,list)=>x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===list.length&&
   list.every(k=>Object.hasOwn(x,k));
 function valid(x,row,next,last){
   if(!row?.symbol||!keys(x,['T','now','symbol','side','entry','exit'])||
      x.T!==row.T||x.now!==row.now||x.symbol!==row.symbol||x.side!==row.side)return false;
   const first=row.entryAudit?.first?.T;
   let previous=0;
   for(const leg of ['entry','exit']){
     if(!Array.isArray(x[leg])||x[leg].length>N)return false;
     for(const point of x[leg]){
       if(!Array.isArray(point)||point.length!==2||!Number.isInteger(point[0])||
          point[0]<0||point[0]>=N||!paperMissLabel(point[1]))return false;
       const t=row[leg+'At']+point[0]*M;
       if(t<=previous||t>last||next&&t>=next.T)return false;
       if(leg==='entry'?row.entry&&(!first||t>=first):!row.entry||first&&t<=first)return false;
       previous=t;
     }
   }
   return previous>0;
 }
 if(allowStorage)try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const d=JSON.parse(raw);
     if(!keys(d,['v','training_eligible','records'])||d.v!==1||d.training_eligible!==false||
        !Array.isArray(d.records)||d.records.length>cap)throw Error();
     observeStart?.('сопровождение',d.records,(x,row)=>paperLegIdentity(x,row)&&
       Array.isArray(x.entry)&&Array.isArray(x.exit)&&(x.entry.length||x.exit.length)&&
       [x.entry,x.exit].every(points=>points.length<=N&&points.every(p=>Array.isArray(p)&&p.length===2&&
         Number.isInteger(p[0])&&p[0]>=0&&p[0]<N&&paperMissLabel(p[1]))));
     const index=new Map(state.log.map((row,i)=>[row.T,i]));
     let previous=0;
     for(const item of d.records){
       const i=index.get(item.T);
       if(item.T<=previous||!valid(item,state.log[i],state.log[i+1],state.last))throw Error();
       previous=item.T;
       items.set(item.T,item);
     }
   }
 }catch{
   blocked=true;items.clear();
   warning='Не удалось сверить записи сопровождения M1. Исходные данные не изменены.';
 }
 function save(saved){
   if(!dirty||blocked||!saved)return;
   try{
     if(localStorage.getItem(key)!==raw){
       blocked=true;warning='Записи сопровождения M1 изменены в другой вкладке.';return;
     }
     const next=dump();
     localStorage.setItem(key,next);raw=next;dirty=false;
   }catch{ /* Unsaved observations remain available in the current tab. */ }
 }
 function observe(row,snap,saved){
   const miss=snap.followFailure;
   if(miss&&Paper.open(row)&&miss.symbol===row.symbol&&miss.entry===(row.status==='planned')){
     const {T,now,symbol,side}=row,leg=miss.entry?'entry':'exit';
     const item=items.get(T)??{T,now,symbol,side,entry:[],exit:[]};
     const updated={...item,[leg]:[...item[leg],[(snap.T-miss.at)/M,miss.failure]]};
     if(miss.at===row[leg+'At']&&valid(updated,row,null,snap.T)){
       items.set(T,updated);
       if(items.size>cap)items.delete(items.keys().next().value);
       dirty=true;
     }
   }
   save(saved);
 }
 function describe(row){
   const item=items.get(row.T),lost=row.status==='gap'?(row.entry?'exit':'entry'):null;
   const lines=[];
   for(const leg of ['entry','exit']){
     const points=item?.[leg]??[];
     if(!points.length&&leg!==lost)continue;
     const grouped=new Map();
     for(const [,code] of points)grouped.set(code,(grouped.get(code)??0)+1);
     const parts=[...grouped].map(([code,n])=>paperMissLabel(code)+' × '+n);
     if(leg===lost&&points.length<N)parts.push('минут без подтверждения причины — '+(N-points.length));
     lines.push((leg==='entry'?'Вход':'Выход')+' M1 · '+parts.join(' · '));
   }
   return lines.map(line=>'<small>'+line+'</small>').join('');
 }
 function render(){
   $('trackingFile').disabled=!items.size;
   set('trackingWarning',[warning,dirty?'Новые наблюдения M1 только в этой вкладке. Скачай их до закрытия.':''].filter(Boolean).join(' '));
 }
 return {observe,save,describe,render,dump};
}

// Compare identities at open, before the normal readers reject orphan rows.
// Never use these observations to import prices, repair the log or infer a loss.
function paperStartEvidence(log){
 const first=log[0],index=new Map(log.map(row=>[row.T,row]));
 const overlap=[],earlier=[];
 let followed=false;
 function observe(label,items,match,selection=false){
   if(!first)return;
   let last=0,count=0,shared=false,rank=false;
   for(const x of items){
     if(!Number.isSafeInteger(x?.T)||x.T<=last||x.T%Radar.MIN||
        !Number.isFinite(x.now)||x.now<x.T||x.now>=x.T+Radar.MIN)return;
     last=x.T;
     const row=index.get(x.T);
     if(!match(x,row))return;
     if(x.T<first.T)count++;
     else if(row&&row.now===x.now){
       shared=true;
       if(row===first&&selection&&Object.hasOwn(x,'followRank'))rank=true;
     }
   }
   if(rank)followed=true;
   if(count)(shared?overlap:earlier).push(label+' ('+count+')');
 }
 function describe(events){
   if(!first)return '';
   index.clear();
   const prefix='При открытии. ';
   if(overlap.length||followed)return prefix+'Начало журнала не совпадает с данными отбора. '+
     (overlap.length?'Записи до начала в источниках с общими решениями — '+overlap.join(', ')+'. ':'')+
     (followed?'Первый план ссылается на сопровождение предыдущего. ':'')+
     'Сравни с прежней выгрузкой JSON.';
   if(earlier.length)return prefix+'Есть более ранние записи без общих решений — '+earlier.join(', ')+
     '. Они могут относиться к другой сессии.';
   const passes=events.filter(e=>e.outcome==='accepted'&&e.T<first.T).length;
   return passes?prefix+'Возможен пропуск в начале журнала. Ранних проходов — '+passes+
     '. Сохранение решений не подтверждено.':'';
 }
 return {observe,describe};
}
function paperLegIdentity(x,row){
 return Paper.valid(x.symbol)&&[1,-1].includes(x.side)&&Object.hasOwn(x,'entry')&&Object.hasOwn(x,'exit')&&
   (!row||row.symbol===x.symbol&&row.side===x.side);
}
function paperSecondIdentity(x,row){
 return paperLegIdentity(x)&&Paper.valid(x.leader)&&x.leader!==x.symbol&&
   (!row||row.symbol===x.leader&&row.eligible>=2);
}
const paperUI=(()=>{
 const key='enot-paper-v1', num=x=>Number.isFinite(x)&&x>0;
 let state=Paper.fresh(),raw=null,warn='',unreadable=false;
 try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const db=JSON.parse(raw);
     if(!validPaperHistory(db,Date.now()))throw Error('damaged');
     state=db;
   }
 }catch{
   unreadable=true;
   warn='Не удалось прочесть журнал. Старые данные не перезаписываются. Новые записи хранятся только в этой вкладке до её закрытия или перезагрузки.';
 }
 // The main ledger has priority. Reserve one character *after* the first
 // successful save. 0 = idle, 1 = failed write, 2 = older uncertainty.
 // Only the live session that set 1 may clear it on a successful retry.
 const flagKey='enot-paper-write-v1';
 let flag=null,uncertain=false,flagError=false,retry=false,conflict=false;
 let savedThrough=state.last;
 const knownFlag=x=>x===null||['0','1','2'].includes(x);
 function beforeClose(e){
   e.preventDefault();
   e.returnValue=true;
 }
 if(!unreadable)try{
   flag=localStorage.getItem(flagKey);
   uncertain=flag==='1'||flag==='2';
   flagError=!knownFlag(flag);
 }catch{flagError=true}
 function mark(value){
   try{
     const observed=localStorage.getItem(flagKey);
     if(!knownFlag(flag))return false;
     if(observed!==flag){
       // Two open sessions failed against the same saved prefix. Neither
       // retry can establish that the other session's tail was recovered.
       if(observed!=='1'&&observed!=='2')return false;
       uncertain=true;
       value='2';
     }
     if(observed!==value)localStorage.setItem(flagKey,value);
     flag=value;
     return localStorage.getItem(flagKey)===flag;
   }catch{return false}
 }
 function saveLedger(){
   if(unreadable||conflict)return false;
   try{
     const next=JSON.stringify(state);
     if(localStorage.getItem(key)!==raw){
       globalThis.addEventListener?.('beforeunload',beforeClose);
       conflict=true;retry=false;
       warn='Другая вкладка изменила журнал. Скачай JSON для сохранения этой сессии.';
       return false;
     }
     localStorage.setItem(key,next);
     raw=next;
     savedThrough=state.last;
   }catch(e){
     globalThis.addEventListener?.('beforeunload',beforeClose);
     retry=true;
     flagError=!mark(uncertain?'2':'1');
     warn=(e?.name==='QuotaExceededError'?'Не хватает места. ':'Не удалось записать журнал. ')+
       'Новые данные только в памяти вкладки. Скачай JSON до перезагрузки или закрытия.';
     return false;
   }
   globalThis.removeEventListener?.('beforeunload',beforeClose);
   retry=false;warn='';
   flagError=!mark(uncertain?'2':'0');
   return true;
 }
 function storageStatus(){
   $('paperRetry').hidden=!retry;
   const through=savedThrough?'Последний сохранённый срез · '+stamp(savedThrough)+' Киев':'Нет сохранённого среза';
   set('paperStorage',unreadable?'':conflict?'Текущая сессия расходится с сохранённым журналом.':through+' · '+(raw?.length??0)+' симв. в основном журнале'+
     (state.last>savedThrough?' · в этой вкладке до '+stamp(state.last):''));
   return [warn,uncertain?'Журнал может быть неполным. Ранее не все срезы удалось подтвердить. Сравни с прежней выгрузкой JSON.':'',
     flagError?'Отметка сохранения недоступна. После перезагрузки предупреждение может исчезнуть.':''].filter(Boolean).join(' ');
 }
 $('paperRetry').onclick=()=>{
   if(!retry)return;
   const saved=saveLedger();
   tracking.save(saved);
   paths.save(saved);
   quotes.save();
   exclusions.save(saved);
   render();
 };
 const startEvidence=paperStartEvidence(state.log);
 const tracking=paperTrackingLog(state,!unreadable,startEvidence.observe);
 const exclusions=paperExclusions(state,!unreadable,startEvidence.observe);
 const choices=paperChoices(state,!unreadable,startEvidence.observe);
 const sources=paperPlanEvidence(state,choices,!unreadable,'source');
 const closes=paperPlanEvidence(state,choices,!unreadable,'close');
 const planReview=paperPlanReview(state,closes,!unreadable);
 const alternatives=paperAlternatives(state,choices,!unreadable,startEvidence.observe);
 const paths=paperPath(state,!unreadable);
 const quotes=paperQuotes(state,!unreadable,startEvidence.observe,{
   ready:()=>!unreadable&&!retry&&!conflict&&savedThrough===state.last,
   matches:()=>localStorage.getItem(key)===raw
 });
 $('quoteRetry').onclick=()=>{quotes.save();render()};
 const stamp=kyivStamp;
 const signed=paperResult;
 // Chart x coordinates are candle opens. A recorded close belongs to the
 // preceding candle, never to the running candle at that same timestamp.
 function chart(symbol,bar,values,closed){
   const marks=[];
   const add=(kind,t,seen,value,side)=>{
     const index=49+(t-bar)/Radar.MIN;
     if(!Number.isInteger(index)||index<0||index>(closed?50:49))return;
     const conflict=kind!=='plan'&&values[index]!==value;
     marks.push({kind,t,seen,value,index,side,conflict});
   };
   for(let i=state.log.length-1;i>=0;i--){
     const r=state.log[i];
     if(r.T+5*Radar.MIN<bar-49*Radar.MIN)break;
     if(r.symbol!==symbol)continue;
     add('plan',r.T,r.now,null,r.side);
     if(num(r.entry))add('entry',r.entryAt,r.entryAudit?.first?.now??null,r.entry,r.side);
     if(r.status==='closed'&&num(r.exit))add('exit',r.exitAt,state.log[i+1]?.now??null,r.exit,r.side);
   }
   return marks.sort((a,b)=>a.t-b.t);
 }
 const exactTime=kyivExact;
 function known(at,seen){
   if(seen==null)return 'время чтения неизвестно';
   return 'известно к '+exactTime(seen)+(seen-at>=Radar.MIN?' · позднее чтение через '+elapsedLabel(seen-at):'');
 }
 function leg(label,at,value,seen,gap){
   if(!num(value))return gap?label+' · нет данных':label+' по плану · '+stamp(at);
   return label+' · закрытие '+stamp(at)+' · '+price(value)+'<small>'+known(at,seen)+'</small>';
 }
 function chartLabel(m){
   const direction=m.side===1?'лонг':'шорт';
   const label=m.kind==='plan'?'План':m.kind==='entry'?'Вход':'Выход';
   return label+' · '+direction+' · '+stamp(m.t)+(m.value===null?'':' · '+price(m.value))+
     ' · '+known(m.t,m.seen)+(m.conflict?' · цена отличается, метка скрыта':'');
 }
 function entryNote(x,end){
   if(!x.entry)return '';
   const quality=entryQuality(x,end),audit=x.entryAudit;
   if(quality==='changed')return 'Расхождение входа · сохранено '+price(x.entry)+' · при повторе '+price(audit.review.price);
   if(quality==='legacy')return 'Время первого чтения входа неизвестно';
   if(quality==='late')return 'Вход прочитан с опозданием';
   if(x.status!=='closed')return '';
   if(quality==='matched')return 'Цена входа при закрытии совпала';
   return end>=x.entryAt+Radar.N*Radar.MIN?'При закрытии вход вне окна':'При закрытии вход повторно не сверен';
 }
 function exitNote(x){
   const a=x.exitAudit,r=a?.review;
   const source={rest:'запрос',stream:'поток',carried:'копия из прошлого ряда'}[a?.source]??'источник неизвестен';
   const start='Первый выход · '+source+' · ';
   if(!r)return start+(state.last>=x.exitAt+Radar.N*Radar.MIN?'сверки нет, окно истекло':'повторно не сверен');
   if(r.price===x.exit)return start+'цена совпала при запросе к '+exactTime(r.now);
   const estimate=Paper.account(x.side,x.entry,r.price).net;
   const exact=v=>String(v).replace('.',',');
   return start+'расхождение к '+exactTime(r.now)+' · '+exact(x.exit)+' → '+exact(r.price)+
     ' · пересчёт после расходов '+signed(estimate)+(paperSign(x.net)*paperSign(estimate)<0?' · знак изменился':'');
 }
 function cohortTable(label,cells){
   const rows={full:'Полный',partial:'Неполный',unknown:'Неизвестен'};
   const times={timely:'До минуты',late:'Минута и более'};
   if(Object.values(cells).some(line=>line.unknown))times.unknown='Нет времени';
   const value=cell=>cell?signed(cell.sum/cell.count)+' <small>n = '+cell.count+'</small>':'—';
   return '<table><caption>'+label+'</caption><thead><tr><th scope="col">Охват</th>'+
     Object.values(times).map(t=>'<th scope="col">'+t+'</th>').join('')+'</tr></thead><tbody>'+
     Object.entries(rows).filter(([key])=>cells[key]).map(([key,name])=>
       '<tr><th scope="row">'+name+'</th>'+Object.keys(times).map(t=>
         '<td>'+value(cells[key][t])+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
 }
 function render(){
   tracking.render();
   exclusions.render(state.log);
   const overall=paperCosts(),groups=paperCohorts(state.log,overall);
   const repeats=paperRepeats(state.log);
   set('paperRepeats',repeats.summary);
   const attempts=[];
   const closedCount=overall.count;
   for(const [i,row] of state.log.entries()){
     const end=state.log[i+1]?.T??state.last;
     if(row.symbol&&Paper.valid(row.symbol))attempts.push({row,end,seen:state.log[i+1]?.now});
   }
   closes.renderCloses(attempts);
   planReview.render(attempts,state.last);
   alternatives.render(attempts,state.last);
   quotes.render(attempts,state.last);
   paths.render(attempts);
   const gaps=state.log.filter(x=>x.status==='gap').length;
   const skipped=state.log.filter(x=>x.status==='skip'||x.status==='stale').length;
   const labels={matched:'Вход совпал при закрытии',changed:'Расхождение входа',late:'Позднее чтение',
     unchecked:'Без повторной сверки при закрытии',legacy:'Нет времени первого чтения'};
   const averages=groups.map(([kind,g])=>
     labels[kind]+' — '+g.count+' · среднее после расходов '+signed(g.sum/g.count));
   const conflicts=[];
   let matched=0;
   for(const {row} of attempts){
     const review=row.exitAudit?.review;
     if(!review)continue;
     if(review.price===row.exit)matched++;
     else conflicts.push(row);
   }
   set('exitCounts','Повторная сверка выхода лидера · совпало '+matched+' · расхождений '+conflicts.length+
     ' · без сверки '+(closedCount-matched-conflicts.length));
   $('exitDetails').hidden=!conflicts.length;
   $('exitList').innerHTML=conflicts.slice().reverse().map(row=>
     '<li>'+row.symbol+' · '+stamp(row.exitAt)+' · исходный итог '+signed(row.net)+' · '+exitNote(row)+'</li>').join('');
   $('paperCohorts').hidden=!closedCount;
   $('cohortTables').innerHTML=groups.map(([kind,g])=>cohortTable(labels[kind],g.cells)).join('');
   $('paperOriginal').hidden=!unreadable||raw===null;
   $('paperPortable').disabled=$('paperFile').disabled=unreadable&&!state.log.length;
   $('paperFile').textContent=unreadable?'Скачать только новую сессию JSON':'Скачать журнал JSON';
   const notice=storageStatus();
   const unavailable=unreadable&&!state.log.length;
   const scope=unreadable?'Только новая сессия. ':retry||conflict?'Включены записи только в этой вкладке. ':'';
   const caution=uncertain||flagError?'Возможны пропуски записей. ':'';
   const range=state.log.length?'Доступные срезы с '+stamp(state.log[0].T)+' по '+stamp(state.last)+
     ' · полнота истории не подтверждена.':'';
   set('costScope',unavailable?'':scope+caution+range);
   set('costTotal',unavailable?'Расчёт расходов недоступен':costLine(overall));
   $('costDetails').hidden=!closedCount;
   $('costGroups').innerHTML=groups.map(([kind,g])=>'<div><b>'+labels[kind]+
     '</b><br>'+costLine(g)+'</div>').join('');
   if(unreadable&&!state.log.length){
     set('paperWarn',warn);set('paperTotals','Итоги журнала недоступны');
     set('paperStatus',raw===null?'Нет доступа к хранилищу.':'Исходная строка доступна отдельно для проверки.');
     $('paperRows').innerHTML='';
     return;
   }
   set('paperTotals',(unreadable?'Только новая сессия · ':uncertain?'Возможны пропуски записей · ':retry||conflict?'Только в этой вкладке · ':'')+'Закрыто '+closedCount+' · пропусков '+skipped+' · пробелов '+gaps+
     (averages.length?' · '+averages.join(' · '):''));
   const disputed=attempts.filter(({row,end})=>entryQuality(row,end)==='changed').length;
   set('paperWarn',[notice,conflicts.length?'Расхождений цены выхода — '+conflicts.length+
     '. В сводке сохранены первые результаты. Пересчёт показан отдельно.':'',disputed?'Расхождений цены входа — '+disputed+'. Итоги рассчитаны по первой записи и показаны отдельно.':''].filter(Boolean).join(' '));
   const x=state.log.at(-1);
   // Local time is advisory. Only a new exchange snapshot can settle the plan.
   const expired=Paper.open(x)&&Date.now()>=(x.entry?x.exitAt:x.entryAt)+Radar.N*Radar.MIN;
   const issues=x?.seriesConflicts||x?.quoteConflicts?
     ' · при выборе исключены пары с конфликтами или ошибками рядов — '+x.seriesConflicts+
     ', с конфликтами котировок — '+x.quoteConflicts:'';
   const waiting=state.disputed?' · конфликт свечей, ждём однозначных данных':'';
   const skip=x?.coverage?.attempts===0?'ни одна пара не попала в проход':
     x?.checked===0?'нет пригодных рядов M1':
     x?.coverage?.quoted===0?'нет свежих котировок':
     'среди проверенных пар с доступными данными нет подходящей';
   set('paperStatus',(!x?'Ожидание первого прохода · без ордеров':
     x.status==='skip'?stamp(x.T)+' · '+skip:
     x.status==='stale'?stamp(x.T)+' · сканирование дольше минуты, пропуск':
     (expired?'По часам устройства окно M1 истекло, нужен новый проход':
      x.status==='entered'?'Виртуальная позиция':'План')+' · '+x.symbol+' · ход 15 мин '+signed(x.drift)+
      ' · спред '+spreadLabel(x.spread)+(!expired&&state.last>=x.exitAt?' · ждём недостающую свечу':''))+issues+waiting+
      (x?(Paper.open(x)?' · при выборе · ':' · охват этого среза · ')+coverageText(x.coverage):''));
   $('paperRows').innerHTML=attempts.slice(-5).reverse().map(({row:x,end,seen})=>{
     const closed=x.status==='closed',gap=x.status==='gap';
     const note=entryNote(x,end);
     const status=expired&&Paper.open(x)?'Нужен новый проход M1':
       ({planned:'План записан',entered:'Ждём выхода',gap:'Нет данных'})[x.status];
     return '<div class="attempt"><div><b>'+x.symbol+' · '+(x.side===1?'Лонг':'Шорт')+'</b><small>Срез '+stamp(x.T)+' · план к '+exactTime(x.now)+' · при выборе · '+coverageText(x.coverage)+'</small>'+choices.repeatNote(x,repeats.byTime.get(x.T))+choices.describe(x)+sources.describe(x)+'</div>'+
       '<div>'+leg('Вход',x.entryAt,x.entry,x.entryAudit?.first?.now,gap)+
       '<div>'+leg('Выход',x.exitAt,x.exit,seen,gap)+'</div>'+
       '<small>'+(gap?'Пробел обнаружен к '+exactTime(seen):closed?'Между закрытиями 3 мин':'По плану 3 мин')+'</small>'+
       (note?'<small>'+note+'</small>':'') +tracking.describe(x)+(closed?'<small>'+exitNote(x)+'</small>':'')+'</div>'+
       (closed?'<div class="'+(paperSign(x.net)>0?'yes':paperSign(x.net)<0?'no':'neutral')+'"><b>Итог '+signed(x.net)+'</b><small>До затрат '+signed(x.gross)+' · расходы '+fmt(x.fees+x.slip,3)+'%</small><small>Комиссия '+fmt(x.fees,6)+'% · модельное проскальзывание '+fmt(x.slip,6)+'%</small></div>':
       '<div class="wake">'+status+'</div>')+'</div>';
   }).join('');
 }
 function download(data,prefix,suffix,type){
   const url=URL.createObjectURL(new Blob([data],{type}));
   const link=document.createElement('a');link.href=url;link.download=prefix+Date.now()+suffix;link.click();
   setTimeout(()=>URL.revokeObjectURL(url),5000);
 }
 $('trackingFile').onclick=()=>download(tracking.dump(),'enot-tracking-','.json','application/json');
 $('exclusionFile').onclick=()=>download(exclusions.dump(),'enot-exclusions-','.json','application/json');
 $('quoteFile').onclick=()=>download(quotes.dump(),'enot-quotes-','.json','application/json');
 $('altOriginal').onclick=()=>{
   const original=alternatives.original();
   if(original!==null)download(original,'enot-alternative-original-','.txt','text/plain;charset=utf-8');
 };
 $('altReviewFile').onclick=()=>download(alternatives.reviewDump(),'enot-alternative-review-','.json','application/json');
 $('altFile').onclick=()=>download(alternatives.dump(),'enot-alternative-','.json','application/json');
 $('pathFile').onclick=()=>download(paths.dump(),'enot-paper-path-','.json','application/json');
 $('planReviewFile').onclick=()=>download(planReview.dump(),'enot-plan-review-','.json','application/json');
 $('planClosesFile').onclick=()=>download(closes.dump(),'enot-plan-m1-closes-','.json','application/json');
 $('planSourcesFile').onclick=()=>download(sources.dump(),'enot-plan-m1-sources-','.json','application/json');
 $('selectionFile').onclick=()=>download(choices.dump(),'enot-selection-','.json','application/json');
 $('paperOriginal').onclick=()=>{
   if(unreadable&&raw!==null)download(raw,'enot-paper-original-','.txt','text/plain;charset=utf-8');
 };
 $('paperPortable').onclick=()=>{
   if(unreadable&&!state.log.length)return;
   const scope=unreadable?'session':conflict?'conflict':retry?'unsaved':'journal';
   const copy=portablePaper(state,scope,uncertain||flagError);
   download(JSON.stringify(copy),'enot-paper-no-training-','.json','application/json');
 };
 $('paperFile').onclick=()=>{
   if(!unreadable||state.log.length)download(JSON.stringify(state),unreadable?'enot-paper-session-':uncertain?'enot-paper-incomplete-':'enot-paper-','.json','application/json');
 };
 render();
 // Only a due, still recoverable leg may displace another REST request.
 // Read the validated ledger, including a plan restored on this page.
 function dueLeg(T){
   const row=state.log.at(-1);
   if(!Paper.open(row)||T<=state.last)return null;
   const entry=row.status==='planned',at=entry?row.entryAt:row.exitAt;
   if(T<at||T>=at+Radar.N*Radar.MIN)return null;
   return {symbol:row.symbol,at,entry};
 }
 return {chart,chartLabel,dueLeg,checkHistory(events){
   if(!unreadable)set('historyStart',startEvidence.describe(events));
   // A trace is diagnostic evidence only. Never manufacture a missing trade.
   if(!unreadable&&events.some(e=>e.outcome==='accepted'&&e.T>savedThrough)){
     uncertain=true;
     render();
   }
 },record(snap){
   let choice,rows,evidence;
   const next=Paper.step(state,snap,false,item=>{choice=item},data=>{rows=data},x=>{evidence=x});
   if(next===state)return false;
   // Only a new decision owns this scan. Never replace plan evidence at entry or exit.
   const decision=next.log.at(-1);
   if(decision?.T===snap.T&&snap.total!==undefined)decision.coverage=decisionCoverage(snap);
   const previous=state;
   state={...next,costRule:Paper.costRule};
   const saved=saveLedger();
   if(choice){
     const prior=state.log.at(-2);
     if(prior?.status==='closed'&&prior.symbol===decision.symbol&&
        snap.followRequest?.symbol===decision.symbol&&prior.exitAudit?.source==='rest'){
       choice.followRank=snap.followRequest.rank;
     }
     choices.add(decision,choice,saved,prior);
   }
   alternatives.observe(snap,rows,choice,saved);
   quotes.observe(previous,decision,snap);
   tracking.observe(previous.log.at(-1),snap,saved);
   exclusions.add(decision,evidence,saved);
   if(choice){
     sources.add(decision,snap,saved);
     closes.add(decision,snap,saved,rows);
   }
   planReview.observe(snap,rows,saved);
   paths.observe(previous,state,snap,rows,saved);
   render();
   return true;
 }};
})();

// Local diagnostics only. Paper.step never consumes these records.
const runHistory=(()=>{
 const key='enot-paper-runs-v1',cap=256;
 const stages={idle:'между проходами',setup:'часы и контракты',wait:'ожидание M1',
   btc:'свечи BTC',alts:'свечи альтов',quotes:'котировки',paper:'журнал'};
 const labels={pending:'нет отметки завершения',accepted:'срез обработан',ignored:'срез не принят',
   user:'остановка вручную',hidden:'вкладка скрыта',panel:'пауза в Штабе',error:'ошибка',
   cooldown:'пауза запросов',limit:'лимит запросов',btc_short:'нет полного ряда BTC',expired:'данные устарели'};
 const pauses=['user','hidden','panel'];
 const okTime=n=>Number.isSafeInteger(n)&&n>0&&n<=8640000000000000;
 const valid=e=>{
   if(!e||Object.keys(e).length!==7||!okTime(e.started)||!okTime(e.id)||
      typeof e.stage!=='string'||!Object.hasOwn(stages,e.stage)||
      typeof e.outcome!=='string'||!Object.hasOwn(labels,e.outcome))return false;
   if(e.outcome==='pending'?e.ended!==null:!okTime(e.ended))return false;
   if(['setup','idle'].includes(e.stage)?e.T!==null:!okTime(e.T)||e.T%Radar.MIN)return false;
   if(e.http!==null&&(!Number.isInteger(e.http)||e.http<100||e.http>599||
      !['error','limit'].includes(e.outcome)))return false;
   if((e.outcome==='limit')!==[418,429].includes(e.http))return false;
   if(e.stage==='idle'&&(!pauses.includes(e.outcome)||e.started!==e.ended))return false;
   if(['accepted','ignored'].includes(e.outcome)&&e.stage!=='paper')return false;
   if(e.outcome==='btc_short'&&e.stage!=='btc'||e.outcome==='expired'&&e.stage!=='quotes')return false;
   return true;
 };
 let raw=null,warning='',active=null;
 let db={v:1,training_eligible:false,through:0,events:[]};
 try{
   raw=localStorage.getItem(key);
   if(raw!==null){
     const d=JSON.parse(raw);
     if(!d||d.v!==1||d.training_eligible!==false||Object.keys(d).length!==4||!okTime(d.through)||
        !Array.isArray(d.events)||d.events.length!==Math.min(cap,d.through)||
        !d.events.every((e,i)=>valid(e)&&e.id===d.through-d.events.length+i+1))throw Error();
     db=d;
   }
 }catch{warning='История проходов недоступна. Старые записи не меняются.'}
 paperUI.checkHistory(warning?[]:db.events);
 function render(){
   const rows=db.events;
   const paused=rows.filter(e=>e.stage==='idle').length;
   const unknown=rows.filter(e=>e.outcome==='pending'&&e!==active).length;
   const failed=rows.filter(e=>e.stage!=='idle'&&!['pending','accepted','ignored'].includes(e.outcome)).length;
   set('runCounts',!rows.length?'нет записей':'прервано '+failed+' · пауз '+paused+
     ' · без завершения '+unknown+(active?' · идёт проход':''));
   set('runWarning',warning?warning+' Новые события только в этой вкладке.':'');
   $('runExport').disabled=!rows.length;
   const last=rows.slice(-8).reverse();
   const issue=rows.slice().reverse().find(e=>e!==active&&!['accepted','ignored'].includes(e.outcome));
   if(issue&&!last.includes(issue))last.push(issue);
   set('runRecent',last.map(e=>'№'+e.id+' · '+kyivStamp(e.started)+
     (e.T?' · M1 '+kyivStamp(e.T):'')+' · '+stages[e.stage]+' · '+(e===active?'идёт проход':labels[e.outcome])+
     (e.http?' · HTTP '+e.http:'')).join('\n'));
 }
 function save(refresh=true){
   if(!warning)try{
     if(localStorage.getItem(key)!==raw)warning='История проходов изменилась в другой вкладке.';
     else{
       const s=JSON.stringify(db);
       localStorage.setItem(key,s);raw=s;
     }
   }catch{warning='Не удалось записать историю проходов.'}
   if(refresh)render();
 }
 function add(stage,outcome){
   const started=Date.now();
   const e={id:++db.through,started,stage,T:null,outcome,http:null,ended:stage==='idle'?started:null};
   db.events.push(e);
   if(db.events.length>cap)db.events.shift();
   return e;
 }
 function finish(outcome,http=null){
   if(!active)return;
   Object.assign(active,{outcome,http,ended:Date.now()});
   active=null;save();
 }
 $('runExport').onclick=()=>{
   if(!db.events.length)return;
   const url=URL.createObjectURL(new Blob([JSON.stringify(db)],{type:'application/json'}));
   const link=document.createElement('a');link.href=url;link.download='enot-paper-runs-'+Date.now()+'.json';link.click();
   setTimeout(()=>URL.revokeObjectURL(url),5000);
 };
 render();
 return {
   start(){active=add('setup','pending');save()},
   progress(stage,T){if(active){Object.assign(active,{stage,T});save(false)}},
   finish,
   stop(cause,http){
     if(active)finish(cause,http);
     else if(pauses.includes(cause)){add('idle',cause);save()}
   }
 };
})();
