'use strict';
// Чистые расчёты графика и урока 1. Без страницы и сети. Строка свечи: [начало UTC мс, O, H, L, C, оборот USDT].
// marks, waiting, validate и next перенесены из пилота 2aea821c. Секундных интервалов нет по решению от 25.12.2026.
const Market=(()=>{
const DAY=86400000;
const frames={'1m':'1 м','3m':'3 м','5m':'5 м','15m':'15 м','1h':'1 ч','4h':'4 ч','1d':'Д','1w':'Н','1M':'Мес'};
const ms={'1m':60000,'3m':180000,'5m':300000,'15m':900000,'1h':3600000,'4h':14400000,'1d':DAY,'1w':7*DAY};
function next(t,f){
 if(f!=='1M')return t+ms[f];
 const d=new Date(t);return Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,1);
}
function validate(rows,f){
 if(!Array.isArray(rows)||!Object.hasOwn(frames,f))throw Error('Нет данных');
 for(let i=0;i<rows.length;i++){
  const [t,o,h,l,c]=rows[i];
  const aligned=f==='1M'?new Date(t).getUTCDate()===1&&t%DAY===0:(t+(f==='1w'?3*DAY:0))%ms[f]===0;
  if(!Number.isSafeInteger(t)||!aligned||![o,h,l,c].every(n=>Number.isFinite(n)&&n>0)||l>Math.min(o,c)||h<Math.max(o,c)||i&&next(rows[i-1][0],f)!==t)throw Error('Разрыв или ошибка в свечах.');
 }
 return rows;
}
// Время среза неизменно. После validate начало последней свечи равно концу предпоследней.
// Если часы прочитаны чуть раньше, только потоковый источник может запросить новый срез.
function parse(raw,f,now){
 if(!Number.isSafeInteger(now))throw Error('Нет времени биржи.');
 if(!Array.isArray(raw)||!raw.length)throw Error('Binance не прислал свечи.');
 const rows=validate(raw.map(x=>{
  if(!Array.isArray(x)||next(x[0],f)!==x[6]+1)throw Error('Неверное время закрытия свечи.');
  return [x[0],...x.slice(1,5).map(Number),Number(x[7])||0];
 }),f);
 if(rows.at(-1)[0]>now)throw Object.assign(Error('Свечи опережают время среза. Повторить запрос в потоке.'),{code:'KLINE_AHEAD'});
 const end=next(rows.at(-1)[0],f);
 if(now-end>Math.min(120000,end-rows.at(-1)[0]))throw Error('Последняя свеча устарела.');
 const open=end>now?rows.pop():null;
 // Логический флаг, массив и запись в другой системе счисления не подтверждают первую сделку.
 const count=raw.at(-1)[8],trades=typeof count==='string'&&/^(0|[1-9][0-9]*)$/.test(count)?Number(count):count;
 return {closed:rows,open,trades:open&&Number.isSafeInteger(trades)&&trades>0?trades:0};
}
// Дописать новые закрытые свечи к прежним. null означает, что нужен полный запрос.
function merge(old,fresh,f){
 if(!old.length||!fresh.length)return null;
 const last=old.at(-1)[0];
 if(fresh.at(-1)[0]<last)throw Error('Пришёл более старый ответ, он отброшен.');
 const at=old.findIndex(r=>r[0]===fresh[0][0]);
 if(at<0)return next(last,f)===fresh[0][0]?old.concat(fresh):null;
 for(let i=at;i<old.length;i++)for(let k=0;k<5;k++)if(old[i][k]!==fresh[i-at]?.[k])return null;
 return old.concat(fresh.slice(old.length-at));
}
// Равные соседние свечи образуют одну полку. Метка появляется только после закрытия w свечей справа.
function marks(rows,w){
 if(![1,2,3].includes(w))throw Error('Неизвестная ширина');
 const all=[];
 for(const field of [3,2]){
  const low=field===3;let prev=null;
  for(let i=0;i<rows.length;i++){
   const start=i,p=rows[i][field];
   while(i+1<rows.length&&rows[i+1][field]===p)i++;
   if(start<w||i+w>=rows.length)continue;
   let ok=true;
   for(let n=1;n<=w;n++)for(const j of [start-n,i+n])if(low?rows[j][field]<=p:rows[j][field]>=p)ok=false;
   if(!ok)continue;
   const tag=!prev?(low?'L':'H'):p===prev.p?(low?'EQL':'EQH'):low?(p>prev.p?'HL':'LL'):(p>prev.p?'HH':'LH');
   all.push({low,i,start,p,prev,tag,confirm:i+w});
   prev={i,p};
  }
 }
 return all.sort((a,b)=>a.i-b.i);
}
// Кандидат у правого края: слева условие выполнено, справа свечей ещё мало.
function waiting(rows,w,low=true){
 const field=low?3:2,beyond=(v,p)=>low?v[field]>p:v[field]<p;
 for(let i=rows.length-1;i>=Math.max(w,rows.length-w);i--){
  const p=rows[i][field];
  let j=i;while(j>0&&rows[j-1][field]===p)j--;
  if(j>=w&&rows.slice(j-w,j).every(v=>beyond(v,p))&&rows.slice(i+1).every(v=>beyond(v,p)))
   return {i,p,low,have:rows.length-i-1,need:w};
 }
 return null;
}
function ticker(text){
 const raw=String(text).trim().toUpperCase().replace(/\.P$/,'').replace('/','');
 const s=raw.endsWith('USDT')?raw:raw+'USDT';
 return raw&&/^[\p{L}0-9_]{1,32}USDT$/u.test(s)?s:'';
}
function decimals(rows){
 let n=0;
 for(const r of rows.slice(-60))for(const p of r.slice(1,5)){
  const [m,e]=String(p).split('e');
  n=Math.max(n,(m.split('.')[1]||'').length-(Number(e)||0));
 }
 return Math.min(n,10);
}
return {frames,next,validate,parse,merge,marks,waiting,ticker,decimals};
})();
if(typeof module!=='undefined')module.exports=Market;
