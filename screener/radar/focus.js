'use strict';
// One selected pair. Nothing in this module writes to the trading or paper ledger.
const FocusM1=(()=>{
 const M=60000;
 const validPrice=p=>Number.isFinite(p)&&p>0;
 // The focused chart also runs standalone, without the scanner.
 function tickPrice(v){
   if(typeof v==='string'&&/^\d+(\.\d+)?$/.test(v))v=Number(v);
   return validPrice(v)?v:null;
 }
 function side(c){
   const mean=n=>c.slice(-n).reduce((a,b)=>a+b,0)/n;
   const fast=mean(9),slow=mean(50),diff=fast-slow;
   return Math.abs(diff)<=Number.EPSILON*64*Math.max(fast,slow)?0:Math.sign(diff);
 }
 function quantile(a,p){
   if(!a.length)return null;
   return a.slice().sort((x,y)=>x-y)[Math.ceil(p*a.length)-1];
 }
 function model(symbol,base){
   if(!base||!Number.isSafeInteger(base.T)||base.T%M||!Array.isArray(base.c)||
      base.c.length<50||!base.c.every(validPrice))throw Error('Неполный ряд М1');
   let values=base.c.slice(-50),bar=base.T,prev=side(values),pending=0,lastE=-1,last=null;
   let hi=null,lo=null;
   let uncertain=false,ended=false,observed=false;
   function gap(){
     if(ended)return [];
     ended=true;
     return [{status:'unknown',dir:pending,bar}];
   }
   function ingest(d,now){
     const k=d?.k;
     if(ended||d?.e!=='kline'||d.s!==symbol||k?.s!==symbol||k.i!=='1m')return null;
     const v=tickPrice(k.c);
     if(!Number.isSafeInteger(k.t)||k.t%M||k.T!==k.t+M-1||typeof k.x!=='boolean'||
        !Number.isSafeInteger(d.E)||d.E<k.t||!Number.isFinite(now)||d.E>now+2000||
        v===null)return {events:gap(),bad:true};
     if(k.t<bar){
       if(k.x&&k.t===bar-M&&v!==values.at(-1))return {events:[{status:'unknown',dir:0,bar:k.t},...gap()],bad:true};
       return null;
     }
     if(k.t!==bar||now-d.E>10000||d.E-k.t> M+10000||
        (k.x&&d.E<k.T))return {events:gap(),bad:true};
     const events=[];
     if(lastE===d.E&&last===v&&!k.x)return null;
     if(d.E<lastE||(last!==null&&d.E===lastE&&last!==v&&!k.x))return {events:gap(),bad:true};
     if((lastE<0?d.E-bar:d.E-lastE)>10000){
       if(!uncertain)events.push({status:'partial',bar,dir:pending});
       uncertain=true;
       // A missing prefix does not erase a later observed cancellation.
       // A gap across an active signal breaks its continuity, even if the price returns.
       if(pending){events.push({status:'unknown',dir:pending,bar});pending=0}
     }
     observed=true;lastE=d.E;last=v;
     const next=values.slice(1).concat(v),dir=side(next);
     const candidate=dir&&dir!==prev?dir:0;
     // A new cumulative extreme can disprove continuity, but its absence cannot prove it.
     const h=tickPrice(k.h),l=tickPrice(k.l);
     if(validPrice(h)&&validPrice(l)&&h>=v&&l<=v&&h>=l){
       const edge=pending>0?l:h;
       const fresh=pending>0?lo!==null&&l<lo:hi!==null&&h>hi;
       if(pending&&candidate===pending&&fresh&&side(values.slice(1).concat(edge))!==pending){
         events.push({status:'unknown',dir:pending,bar});pending=0;uncertain=true;
       }
       hi=h;lo=l;
     }
     if(pending&&candidate!==pending){
       events.push({status:'cancelled',dir:pending,bar});
       pending=0;
     }
     if(candidate){
       if(k.x)events.push({status:pending?'confirmed':'closeOnly',dir:candidate,bar});
       else if(!pending){pending=candidate;events.push({status:'early',dir:pending,bar})}
     }
     const result={events,points:values.concat(v),bar,price:v,closed:k.x,uncertain};
     if(k.x){
       values=next;bar+=M;prev=dir;pending=0;last=null;hi=lo=null;uncertain=false;observed=false;
     }
     return result;
   }
   return {ingest,gap,get pending(){return pending},get bar(){return bar},get seen(){return observed}};
 }
 // Measure only an actual rendered revision. Hidden, superseded and stopped frames are excluded.
 function meter(raf,clock,visible,done){
   const samples=[];
   let revision=0,discarded=0,oldest=null;
   function submit(tick,render){
     const id=++revision;oldest??=tick.received;
     const skip=()=>{tick.frame=null;discarded++;if(revision===id&&!visible())oldest=null};
     raf(()=>{
       if(revision!==id||!visible())return skip();
       render();tick.domMs=clock()-tick.received;
       raf(()=>{
         if(revision!==id||!visible())return skip();
         const t=clock();
         tick.frame=t;tick.frameMs=t-tick.received;
         samples.push(t-(oldest??tick.received));oldest=null;if(samples.length>500)samples.shift();
         done({n:samples.length,p95:quantile(samples,.95),p99:quantile(samples,.99),discarded});
       });
     });
   }
   return {submit,cancel(){revision++;oldest=null},samples};
 }
 return {model,meter,quantile,side};
})();
if(typeof module!=='undefined')module.exports=FocusM1;

// A separate public socket, selected explicitly from an already checked row.
function installFocus(mode='shadow',observer=null,makeSocket=()=>new WebSocket('wss://fstream.binance.com/market/ws')){
 if(!['fixture','shadow','replay'].includes(mode))throw Error('Недопустимый режим');
 const source='binance-usdm-focus-m1';
 // Allocate on first selection. A reload or cloned tab must start a fresh identity.
 let tab=null,stream=0,sequence=0;
 function session(){
   if(!tab)tab=crypto.randomUUID();
   return {source,mode,tab,stream:++stream};
 }
 const label={early:'Предварительно',confirmed:'Пересечение видно на закрытии',cancelled:'Отменено',
   closeOnly:'Пересечение на закрытии',partial:'Неполная минута',unknown:'Разрыв · исход неизвестен'};
 let current=null,stoppedBinding=null;
 const history=[];
 // Opt-in local adapter only. A failed observer disables evidence for this selection.
 function notify(a,kind,value){
   if(!observer||a.observerFailed)return;
   try{observer[kind](value)}catch{a.observerFailed=true}
 }
 function record(a,event,tick){
   const entry={...a.identity,seq:++sequence,symbol:a.symbol,interval:'1m',...event,tick};
   history.push(entry);
   // Never mutate the observed data later when a rendered-frame estimate arrives.
   notify(a,'event',JSON.parse(JSON.stringify(entry)));
   if(history.length>500)history.shift();
   $('focusExport').disabled=false;
 }
 function list(){
   set('focusLog',history.slice(-5).reverse().map(x=>time(x.bar)+'  '+x.symbol+'  '+label[x.status]+
     (x.dir>0?' ↑':x.dir<0?' ↓':'')).join('\n'));
 }
 function stopFocus(reason='Поток остановлен'){
   const a=current;if(!a)return;
   current=null;a.resize?.disconnect();a.meter.cancel();clearTimeout(a.timeout);
   if(a.ws){
     a.ws.onmessage=a.ws.onerror=a.ws.onclose=a.ws.onopen=null;
     try{a.ws.close()}catch{}
   }
   if(a.lastE!==undefined||a.failed){
     for(const event of a.model.gap())record(a,event,{exchange:null,lastExchange:a.lastE??null,local:Date.now(),received:performance.now(),origin:performance.timeOrigin,reason});
   }
   stoppedBinding=a.observerFailed?null:{...a.identity,symbol:a.symbol,through:sequence,streamStopped:true};
   $('focusStop').disabled=true;
   $('focusPlot').hidden=true;
   if(mode==='shadow')set('focusPaper','');
   set('focusText',a.symbol+' · '+reason);list();
 }
 function drawLine(values,symbol,bar,closed){
   const canvas=$('focusPlot'),ctx=canvas.getContext('2d');
   canvas.hidden=false;
   // Draw in CSS pixels. The shadow chart has an explicit CSS width and height.
   const rect=mode==='shadow'&&canvas.getBoundingClientRect?.();
   const width=rect?.width||900,height=rect?.height||120;
   if(rect?.width&&rect.height){
     const scale=Math.min(3,Math.max(1,globalThis.devicePixelRatio||1));
     const w=Math.round(width*scale),h=Math.round(height*scale);
     if(canvas.width!==w)canvas.width=w;
     if(canvas.height!==h)canvas.height=h;
     ctx.setTransform(w/width,0,0,h/height,0,0);
   }
   const low=Math.min(...values),high=Math.max(...values),span=high-low;
   const step=(width-14)/(values.length-1);
   const x=i=>7+step*i;
   // Leave room for the outline before the next minute on narrow screens.
   const half=Math.min(4.5,step*.7);
   const y=v=>span?height-12-(height-24)*((v-low)/span):height/2;
   ctx.clearRect(0,0,width,height);
   ctx.lineJoin='round';
   ctx.beginPath();ctx.strokeStyle='#62e1bc';ctx.lineWidth=2;
   values.forEach((v,i)=>i?ctx.lineTo(x(i),y(v)):ctx.moveTo(x(i),y(v)));ctx.stroke();
   const marks=mode==='shadow'&&typeof paperUI!=='undefined'?paperUI.chart(symbol,bar,values,closed):[];
   const arrows=[];
   // A new plan or another guide can cross a previous arrow. Paint arrows last.
   for(const m of marks){
     if(m.conflict)continue;
     const px=x(m.index);
     ctx.beginPath();
     if(m.kind==='plan'){
       ctx.strokeStyle='#8db6ff';ctx.lineWidth=2;
       ctx.moveTo(px,2);ctx.lineTo(px,height-2);ctx.stroke();
       continue;
     }
     const py=y(m.value),entry=m.kind==='entry',color=entry?'#ffffff':'#ff9394';
     ctx.strokeStyle=color;ctx.lineWidth=1.5;ctx.setLineDash([5,4]);
     ctx.moveTo(px,py);ctx.lineTo(width,py);ctx.stroke();ctx.setLineDash([]);
     arrows.push({px,py,color,dy:entry?9:-9});
   }
   ctx.beginPath();ctx.arc(x(values.length-1),y(values.at(-1)),3,0,2*Math.PI);
   ctx.fillStyle='#ffc36c';ctx.fill();
   for(const {px,py,color,dy} of arrows){
     ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(px-half,py+dy);
     ctx.lineTo(px+half,py+dy);ctx.closePath();
     ctx.strokeStyle='#0b1018';ctx.lineWidth=2;ctx.stroke();
     ctx.fillStyle=color;ctx.fill();
   }
   if(mode==='shadow'){
     set('focusPaper',marks.length?'Виртуальные события · '+symbol+' · синяя линия — срез плана, ▲ белый вход, ▼ красный выход. Время закрытия по Киеву.\n'+
       marks.map(paperUI.chartLabel).join('\n'):'');
   }
 }
 function select(symbol){
   if(!valid(symbol))return;
   stopFocus('Пара сменена');
   // Never let a failed new selection inherit the previously stopped choice.
   stoppedBinding=null;
   const base=snap?.res.find(([s])=>s===symbol)?.[1];
   $('focusBox').hidden=false;
   if(mode!=='fixture')$('focusBox').scrollIntoView?.({block:'nearest'});
   set('focusSpeed','Для оценки задержки нужны новые кадры.');
   const exchangeNow=()=>snap.now+(Date.now()-snap.local);
   if(!running||document.hidden||!base||base.T!==snap.T||Math.floor(exchangeNow()/60000)*60000!==base.T)
     return set('focusText',symbol+' · дождись свежего ряда М1 и выбери пару снова.');
   let identity;
   try{identity=session()}catch{return set('focusText','Нет идентификатора вкладки. Выбери защищённый локальный контекст.')}
   const a=current={symbol,identity,model:FocusM1.model(symbol,base)};
   notify(a,'select',{binding:{...identity,symbol,through:sequence},origin:performance.timeOrigin,mono:performance.now()});
   set('focusText',symbol+' · жду обновление М1');
   $('focusStop').disabled=false;
   const die=()=>{if(current===a){a.failed=true;stopFocus('Нет свежих данных · выбери пару заново')}};
   const arm=()=>{clearTimeout(a.timeout);a.timeout=setTimeout(die,12000)};
   a.meter=FocusM1.meter(fn=>requestAnimationFrame(fn),()=>performance.now(),
     ()=>current===a&&!document.hidden,stats=>{
       set('focusSpeed','Первое ожидающее обновление → кадр, мс · p95 '+fmt(stats.p95,1)+' · p99 '+fmt(stats.p99,1)+
        ' · кадров '+stats.n+' · пропущено '+stats.discarded+(stats.n<100?' · мало данных':''));
     });
   if(mode==='shadow'&&typeof ResizeObserver==='function'){
     a.resize=new ResizeObserver(()=>{
       if(current===a&&!document.hidden)a.repaint?.();
     });
     a.resize.observe($('focusPlot'));
   }
   arm();
   try{
     const ws=a.ws=makeSocket();
     ws.onerror=ws.onclose=die;
     ws.onopen=()=>{
       if(current!==a)return;
       try{ws.send(JSON.stringify({method:'SUBSCRIBE',params:[symbol.toLowerCase()+'@kline_1m'],id:1}))}catch{die()}
     };
     ws.onmessage=e=>{
       if(current!==a)return;
       const tick={received:performance.now(),local:Date.now(),origin:performance.timeOrigin};
       let d;try{d=JSON.parse(e.data)}catch{return die()}
       if(!d||d.code!==undefined)return die();
       const update=a.model.ingest(d,exchangeNow());
       if(!update)return;
       tick.exchange=d.E;tick.price=update.price;
       if(!update.bad)a.lastE=d.E;
       tick.lastExchange=a.lastE??null;
       for(const event of update.events)record(a,event,tick);
       if(update.bad)return die();
       arm();
       const pending=a.model.pending;
       a.meter.submit(tick,()=>{
         a.repaint=()=>drawLine(update.points,symbol,update.bar,update.closed);
         a.repaint();
         const state=update.closed?'закрыта':pending?'предварительно '+(pending>0?'↑':'↓'):'формируется';
         set('focusText',symbol+' · '+time(update.bar)+' · '+price(update.price)+' · '+state+
          (update.uncertain?' · неполная минута':''));
         list();
       });
     };
   }catch{die()}
 }
 $('focusStop').onclick=()=>stopFocus();
 $('focusExport').onclick=()=>{
   const payload={v:2,source,mode,tab,through:sequence,events:history};
   if(mode==='fixture'){
     const evicted=sequence-history.length;
     Object.assign(payload,{synthetic:true,training_eligible:false,firstSeq:history[0]?.seq??null,evicted});
     set('fixtureRange',evicted?'В файле события № '+(evicted+1)+'–'+sequence+'. Из начала вкладки вытеснено — '+evicted+'.':
       'Выгружено событий с начала вкладки — '+sequence+'.');
   }
   const url=URL.createObjectURL(new Blob([JSON.stringify(payload)],{type:'application/json'}));
   const link=document.createElement('a');link.href=url;
   link.download=mode==='fixture'?'enot-fixture-m1-events.json':'enot-m1-events.json';link.click();
   setTimeout(()=>URL.revokeObjectURL(url),5000);
 };
 const activeBinding=()=>current&&!current.observerFailed?{...current.identity,symbol:current.symbol,through:sequence}:null;
 return {select,stop:stopFocus,binding:activeBinding,decisionBinding:()=>current?activeBinding():stoppedBinding?{...stoppedBinding}:null};
}
