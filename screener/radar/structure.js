'use strict';
(function(){
const frames={'15s':'15 с','30s':'30 с','1m':'1 м','3m':'3 м','5m':'5 м','15m':'15 м','1h':'1 ч','4h':'4 ч','1d':'Д','1w':'Н','1M':'Мес'};
const ms={ '15s':15000,'30s':30000,'1m':60000,'3m':180000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000,'1d':86400000,'1w':604800000 };
function next(t,f){
 if(f!=='1M')return t+ms[f];
 const d=new Date(t);return Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,1)
}
function validate(rows,f){
 if(!Array.isArray(rows)||!Object.hasOwn(frames,f))throw Error('Нет данных');
 for(let i=0;i<rows.length;i++){
  const [t,o,h,l,c]=rows[i];
  const aligned=f==='1M'?new Date(t).getUTCDate()===1&&t%86400000===0:(t+(f==='1w'?3*86400000:0))%ms[f]===0;
  if(!Number.isSafeInteger(t)||!aligned||![o,h,l,c].every(n=>Number.isFinite(n)&&n>0)||l>Math.min(o,c)||h<Math.max(o,c)||i&&next(rows[i-1][0],f)!==t)throw Error('Разрыв или ошибка свечей. Разметка остановлена.');
 }
 return rows
}
// AI02's equal adjacent bars form one shelf. No labels before the right flank closes.
function marks(rows,w){
 if(![1,2,3].includes(w))throw Error('Неизвестная ширина');
 const all=[];
 for(const field of [3,2]){
  const low=field===3; let prev=null;
  for(let i=0;i<rows.length;i++){
   const start=i,p=rows[i][field];
   while(i+1<rows.length&&rows[i+1][field]===p)i++;
   if(start<w||i+w>=rows.length)continue;
   let ok=true;
   for(let n=1;n<=w;n++)for(const j of [start-n,i+n])if(low?rows[j][field]<=p:rows[j][field]>=p)ok=false;
   if(!ok)continue;
   const tag=!prev?(low?'L':'H'):p===prev.p?(low?'EQL':'EQH'):low?(p>prev.p?'HL':'LL'):(p>prev.p?'HH':'LH');
   all.push({low,i,start,p,prev,tag,confirm:i+w});
   prev={i,p}
  }
 }
 return all.sort((a,b)=>a.i-b.i)
}
function tradeBars(trades,f,now){
 const step=ms[f];if(!['15s','30s'].includes(f)||!trades.length)throw Error('Нет ленты сделок');
 let last,bar;const out=[];
 const first=(Math.floor(trades[0].T/step)+1)*step;
 for(const q of trades){
   const t=Math.floor(q.T/step)*step,p=Number(q.p);
   if(!Number.isSafeInteger(q.a)||!Number.isSafeInteger(q.T)||!Number.isFinite(p)||p<=0||last&&(q.a!==last.a+1||q.T<last.T))throw Error('Пропуск в ленте сделок');
   last=q;
   if(t<first||t+step>now)continue;
   if(!bar||t!==bar[0]){bar=[t,p,p,p,p];out.push(bar)}
   else{bar[2]=Math.max(bar[2],p);bar[3]=Math.min(bar[3],p);bar[4]=p}
 }
 // If a time bucket had no trades, keep only the continuous recent segment.
 let s=out.length-1;
 while(s>0&&out[s][0]-out[s-1][0]===step)s--;
 return validate(out.slice(Math.max(0,s)),f)
}
async function market(symbol,f,read,signal){
 if(!/^[A-Z0-9]{1,24}USDT$/.test(symbol)||!Object.hasOwn(frames,f))throw Error('Проверь тикер');
 const now=(await read('time',signal)).serverTime;
 if(!Number.isSafeInteger(now))throw Error('Нет времени биржи');
 const s='symbol='+symbol;
 let rows=[];
 if(f.endsWith('s')){
  let trades=await read('aggTrades?'+s+'&limit=1000',signal);
  for(let i=0;i<8;i++){
   rows=tradeBars(trades,f,now);
   if(rows.length>=48||i===7||trades[0].a<1000)break;
   const older=await read('aggTrades?'+s+'&limit=1000&fromId='+(trades[0].a-1000),signal);
   if(!older.length)break;
   trades=older.concat(trades)
  }
 }else{
  const raw=await read('klines?'+s+'&interval='+f+'&limit=151',signal);
  rows=validate(raw.filter(x=>x[6]<now).map(x=>{
   if(next(x[0],f)!==x[6]+1)throw Error('Проверь время закрытия');
   return [x[0],...x.slice(1,5).map(Number)]
  }),f)
 }
 if(rows.length<5)throw Error('Мало непрерывных закрытых свечей. Выбери другой интервал.');
 if(next(next(rows.at(-1)[0],f),f)<=now)throw Error('Последняя закрытая свеча отсутствует');
 return rows.slice(-150)
}
const stamp=(t,full=false)=>new Date(t).toISOString().slice(full?0:11,19).replace('T',' ');
const value=p=>Number(p.toPrecision(11)).toLocaleString('ru-RU',{maximumFractionDigits:10});
const color=t=>({HL:'#65e2bf',LL:'#ff9988',HH:'#65e2bf',LH:'#ff9988'}[t]||'#e7c679');
function waiting(rows,w){
 for(let i=rows.length-1;i>=Math.max(w,rows.length-w);i--){
  const p=rows[i][3];
  let j=i;while(j>0&&rows[j-1][3]===p)j--;
  if(j>=w&&rows.slice(j-w,j).every(v=>v[3]>p)&&rows.slice(i+1).every(v=>v[3]>p))
   return {i,p,have:rows.length-i-1,need:w}
 }
 return null
}
function chart(rows,f,points,selected,count,pending=null){
 const n=rows.length,start=Math.max(0,n-count),visible=rows.slice(start);
 const W=1100,H=414,L=27,R=103,step=(W-L-R)/Math.max(9,visible.length), x=i=>L+(i-start+.5)*step;
 const lo=Math.min(...visible.map(v=>v[3])),hi=Math.max(...visible.map(v=>v[2])),scale=(hi-lo)||hi*.002;
 const y=p=>H-59-(p-lo)/scale*(H-122);
 let pic='<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="414" viewBox="0 0 1100 414" font-family="DejaVu Sans, sans-serif" font-size="13" role="group" aria-label="Свечи и локальная структура"><rect width="1100" height="414" fill="#101b29"/>';
 for(let k=0;k<=4;k++){
  const p=lo+scale*k/4,a=y(p);
  pic+='<path d="M18 '+a+' H1000" stroke="#253547"/><text x="1088" y="'+(a+4)+'" text-anchor="end" fill="#9daec3">'+value(p)+'</text>'
 }
 const active=points[selected];
 if(active&&active.prev&&active.prev.i>=start)pic+='<path d="M'+x(active.prev.i)+' '+y(active.prev.p)+' L'+x(active.i)+' '+y(active.p)+'" stroke="#facc80" stroke-width="1.8" stroke-dasharray="5 4"/>';
 for(let i=start;i<n;i++){
   const [t,o,h,l,c]=rows[i],px=x(i),ink=c>=o?'#38ceb2':'#f37880',bw=Math.min(step*.62,34);
   if(active&&(i===active.i||i===active.confirm))pic+='<rect x="'+(px-step*.45)+'" width="'+step*.9+'" y="7" height="380" fill="'+(i===active.i?'#f5c473':'#7eb0ff')+'" opacity=".10"/>';
   pic+='<g><title>'+stamp(t,true)+' UTC · O '+value(o)+' H '+value(h)+' L '+value(l)+' C '+value(c)+'</title><path d="M'+px+' '+y(h)+' V'+y(l)+'" stroke="'+ink+'" stroke-width="1.7"/><rect x="'+(px-bw/2)+'" y="'+Math.min(y(o),y(c))+'" width="'+bw+'" height="'+Math.max(1.4,Math.abs(y(o)-y(c)))+'" fill="'+ink+'"/></g>';
   if((i-start)%Math.ceil(visible.length/7)===0){
    const s=stamp(t,true),txt=f==='1M'?s.slice(0,7):['1d','1w'].includes(f)?s.slice(5,10):['1h','4h'].includes(f)?s.slice(5,16):s.slice(11,f.endsWith('s')?19:16);
    pic+='<text x="'+Math.max(47,px)+'" y="406" fill="#90a6c1" text-anchor="middle">'+txt+'</text>'
   }
 }
 const boxes=[];
 points.forEach((m,k)=>{
  if(m.i<start)return;
  const px=x(m.i),off=m.low?1:-1,py=y(m.p),c=color(m.tag);
  let ty=py+off*22;
  if(boxes.some(([a,b])=>Math.abs(a-px)<41&&Math.abs(b-ty)<23))ty+=off*24;
  boxes.push([px,ty]);
  pic+='<g data-mark="'+k+'" tabindex="0" role="button" aria-label="'+m.tag+' '+value(m.p)+'" style="cursor:pointer"><title>'+m.tag+' · '+value(m.p)+' · '+stamp(rows[m.i][0],true)+' UTC</title><path d="M'+px+' '+(py+off*3)+' V'+ty+'" stroke="'+c+'"/><rect x="'+(px-19)+'" y="'+(ty-11)+'" width="38" height="22" rx="6" fill="'+(k===selected?c:'#101b29')+'" stroke="'+c+'"/><text font-size="14" font-weight="bold" text-anchor="middle" x="'+px+'" y="'+(ty+5)+'" fill="'+(k===selected?'#101b29':c)+'">'+m.tag+'</text></g>'
 });
 if(pending){
   const px=x(pending.i),py=y(pending.p)+21;
   pic+='<g><title>Ожидание подтверждения</title><circle cx="'+px+'" cy="'+py+'" r="10" fill="#101b29" stroke="#f4c775" stroke-dasharray="3 2"/><text x="'+px+'" y="'+(py+5)+'" font-size="14" text-anchor="middle" fill="#f4c775">?</text></g>';
 }
 return pic+'</svg>'
}
if(typeof module!=='undefined'&&module.exports){module.exports={waiting,validate,marks,chart,market,next,tradeBars,frames};return}
const root=document.getElementById('enotSwing');
if(!root||!root.querySelector)return;
const el=id=>root.querySelector('#sw'+id);
const archive=/* SNAPSHOT */{};
let f='15m',symbol='BTCUSDT',source='',rows=[],end=0,chosen=-1,current=[],job=null;
const cache=new Map();
function info(){
 const q=current[chosen];
 if(!el('Layer').checked){el('Note').textContent='Разметка скрыта. Расчёт сохранён.';return}
 if(!q){el('Note').textContent='Пока нет подтверждённых точек на этом участке.';return}
 const d={L:'Опорный минимум',H:'Опорный максимум',HL:'Минимум выше предыдущего',LL:'Минимум ниже предыдущего',LH:'Максимум ниже предыдущего',HH:'Максимум выше предыдущего',EQL:'Равные минимумы',EQH:'Равные максимумы'}[q.tag];
 const when=i=>stamp(rows[i][0],true).slice(5,f.endsWith("s")?19:16);
 el('Note').textContent=q.tag+' · '+d+'   '+(q.prev?value(q.prev.p)+' ('+when(q.prev.i)+') → ':'')+value(q.p)+' ('+when(q.i)+')'+(q.start!==q.i?' · равные свечи подряд':'')+'   ·   подтверждение '+stamp(next(rows[q.confirm][0],f),true)+' UTC';
}
function render(selectLatest=true){
 const show=el('Layer').checked,span=Number(el('Width').value),v=rows.slice(0,end);
 const mode=el('Mode').value;
 current=show?marks(v,span).filter(m=>(mode==='all'||m.low===(mode==='low'))&&m.i>=end-42):[];
 if(selectLatest)chosen=current.length-1;
 const pending=show&&mode!=='high'?waiting(v,span):null;
 el('Wait').textContent=pending?'?   Минимум '+value(pending.p)+' · справа закрыто '+pending.have+' из '+pending.need+' свечей. Пока это кандидат.':'';
 el('Canvas').innerHTML=chart(v,f,current,chosen,42,pending);
 el('Heading').textContent=symbol+'.P · '+frames[f];
 el('Meta').textContent=source+' · '+stamp(v[Math.max(0,end-42)][0],true)+' — '+stamp(next(v.at(-1)[0],f),true)+' UTC';
 el('Range').max=rows.length;el('Range').min=Math.min(rows.length,5);el('Range').value=end;
 el('Count').textContent=end+' / '+rows.length;
 el('Tv').href='https://www.tradingview.com/chart/?symbol=BINANCE%3A'+symbol+'.P&interval='+({'15s':'15S','30s':'30S','1m':'1','3m':'3','5m':'5','15m':'15','1h':'60','4h':'240','1d':'1D','1w':'1W','1M':'1M'}[f]);
 info()
}
function setView(sym,period,data,src){
 validate(data,period); if(!data.length)throw Error('Нет свечей');
 symbol=sym; f=period;rows=data;source=src;end=rows.length;
 for(const b of el('Periods').children)b.setAttribute('aria-pressed',String(b.dataset.frame===f));
 render();el('Canvas').scrollLeft=el('Canvas').scrollWidth
}
async function load(period,refresh=false){
 const raw=el('Symbol').value.trim().toUpperCase().replace(/\.P$/,'');
 const sym=raw.endsWith('USDT')?raw:raw+'USDT';
 if(job)job.abort();job=null;
 if(!raw||!/^[A-Z0-9]{1,24}USDT$/.test(sym)){el('Status').textContent='Введи тикер, например BTC.';return}
 const ctrl=new AbortController();job=ctrl;
 const id=sym+'/'+period;
 el('Status').textContent='';
 try{
  if(!refresh&&cache.has(id))return setView(sym,period,cache.get(id),'Снимок Binance');
  if(!refresh&&sym==='BTCUSDT'&&archive[period])return setView(sym,period,archive[period],'Архив TradingView');
  el('Status').textContent='Загружаю '+sym+' · '+frames[period]+'…';
  const data=await market(sym,period,get,ctrl.signal);
  if(job!==ctrl)return;
  cache.set(id,data);setView(sym,period,data,period.endsWith('s')?'Снимок сделок Binance':'Снимок Binance');
  el('Status').textContent='';
 }catch(e){
  if(job===ctrl)el('Status').textContent=sym+' · '+frames[period]+' не загружено. '+(e instanceof TypeError?'Проверь доступ к Binance.':e.message)+' '+(rows.length?'Остался прежний график.':'');
 }finally{if(job===ctrl)job=null}
}
for(const [id,label] of Object.entries(frames)){
 const b=document.createElement('button');b.type='button';b.textContent=label;b.dataset.frame=id;b.onclick=()=>load(id);el('Periods').appendChild(b)
}
for(const id of ['Layer','Width','Mode'])el(id).onchange=()=>{if(rows.length)render()};
el('Refresh').onclick=()=>load(f,true);
el('Symbol').onkeydown=e=>{if(e.key==='Enter')load(f,true)};
el('Canvas').onclick=e=>{const m=e.target.closest('[data-mark]');if(!m)return;chosen=Number(m.dataset.mark);render(false)};
el('Canvas').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();el('Canvas').onclick(e)}};
function move(t){if(rows.length){end=Math.min(rows.length,Math.max(5,t));render()}}
el('Range').oninput=e=>move(Number(e.target.value));
el('Prev').onclick=()=>move(end-1);el('Next').onclick=()=>move(end+1);
if(archive[f])setView(symbol,f,archive[f],'Архив TradingView');
else el('Status').textContent='Нажми «Обновить» для загрузки закрытых свечей Binance.';
})();
