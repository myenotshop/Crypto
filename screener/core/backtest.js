'use strict';
// node backtest.js ПАПКА progress.json — прогон по PROTOCOL.md. Данные готовит history.py months.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const Market=require('./market.js'),Trade=require('./trade.js');
const WEEK=7*864e5,CLOSED=Date.UTC(2026,6,1),COINS=200,BOOT=2000;
const versions=['15m','1h','4h'].flatMap(tf=>[1,2,3].map(width=>({tf,width,main:tf==='1h'&&width===1})));
function random(seed){return ()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296}}
// Только полные старшие свечи, границы UTC. ended: монету сняли с торгов, её последняя неполная свеча уже не изменится и остаётся.
function group(rows,tf,ended=false){
 if(tf==='15m')return rows;
 const step={'1h':4,'4h':16}[tf],size=step*900000,out=[];
 for(let i=rows.findIndex(r=>r[0]%size===0);i>=0&&(i+step<=rows.length||ended&&i<rows.length);i+=step){
  const g=rows.slice(i,i+step);
  out.push([g[0][0],g[0][1],Math.max(...g.map(r=>r[2])),Math.min(...g.map(r=>r[3])),g.at(-1)[4],g.reduce((s,r)=>s+r[5],0)]);
 }
 return out;
}
const sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>a.length?sum(a)/a.length:null;
const quantile=(a,q)=>{const s=[...a].sort((x,y)=>x-y),k=(s.length-1)*q,i=Math.floor(k);return s[i]+((s[i+1]??s[i])-s[i])*(k-i)};
// Перевыборка блоками по 4 недели сразу по всем монетам: сделки одной недели не считаются независимыми.
function interval(trades,first,weeks,seed){
 const n=new Float64Array(weeks),r=new Float64Array(weeks),rnd=random(seed),out=[];
 for(const x of trades){const w=Math.floor((x.opened-first)/WEEK);if(!(w>=0&&w<weeks))throw Error('Сделка вне общих недель');n[w]++;r[w]+=x.netR}
 for(let b=0;b<BOOT;b++){
  let N=0,R=0;
  for(let k=0;k<weeks;k+=4){const s=Math.floor(rnd()*weeks);for(let j=0;j<4;j++){const w=(s+j)%weeks;N+=n[w];R+=r[w]}}
  if(N)out.push(R/N);
 }
 return [quantile(out,.025),quantile(out,.975)];
}
function study(v,sets){
 // Порядок монет задаём сами: от него зависят монетки и просадка при выходах в одно время.
 sets=[...sets].sort((a,b)=>a.symbol<b.symbol?-1:a.symbol>b.symbol?1:0);
 const cfg={...Trade.base,width:v.width},first=Math.min(...sets.map(s=>s.rows[0][0])),last=Math.max(...sets.map(s=>s.rows.at(-1)[0])),weeks=Math.floor((last-first)/WEEK)+1;
 const data=sets.map(s=>{const rows=Market.validate(group(s.rows,v.tf,!!s.ended),v.tf);return {...s,rows,at:Trade.decisions(rows,v.width)}});
 // Сделку, открытую при снятии монеты, закрывает Trade.finish. bad: рядом плохой исход, правила в VIRTUAL.md.
 const run=(flip,bad=false)=>data.map(s=>{
  const state=Trade.create(),opt={at:s.at,funding:s.funding,flip},events=Trade.advance(state,s.rows,v.tf,cfg,opt);
  if(s.ended)events.push(...Trade.finish(state,s.rows,v.tf,cfg,opt,'delisted',bad));
  return {state,symbol:s.symbol,events};
 });
 const real=run(null),exits=real.flatMap(x=>x.events.filter(e=>e.type==='exit').map(e=>({...e,symbol:x.symbol}))).sort((a,b)=>a.t-b.t);
 const dead=exits.filter(e=>e.why==='delisted'),worst=dead.length?run(null,true).flatMap(x=>x.events.filter(e=>e.type==='exit')):[];
 const why={},skips={};
 for(const x of real)for(const e of x.events){if(e.type==='exit')why[e.why]=(why[e.why]||0)+1;if(e.type==='skip')skips[e.why]=(skips[e.why]||0)+1}
 let peak=0,total=0,drop=0;const curve=new Array(weeks).fill(0);
 for(const e of exits){total+=e.netR;peak=Math.max(peak,total);drop=Math.max(drop,peak-total);curve[Math.min(weeks-1,Math.floor((e.t-first)/WEEK))]+=e.netR}
 for(let i=1;i<weeks;i++)curve[i]+=curve[i-1];
 const seed=v.width*1000+v.tf.length*100+v.tf.charCodeAt(0),coin=[];
 for(let k=0;k<COINS;k++){const r=random(seed*1e4+k);coin.push(mean(run(()=>r()<.5).flatMap(x=>x.events.filter(e=>e.type==='exit').map(e=>e.netR))))}
 const net=mean(exits.map(e=>e.netR));
 const half=first+(last-first)/2;
 return {...v,trades:exits.length,open:real.filter(x=>x.state.pos).length,netR:net,interval:interval(exits,first,weeks,seed),grossR:mean(exits.map(e=>e.r)),
  costR:mean(exits.map(e=>e.costs/(Math.abs(e.entry-e.stop)*e.qty))),fundingR:mean(exits.map(e=>e.funding/(Math.abs(e.entry-e.stop)*e.qty))),
  wins:mean(exits.map(e=>+(e.net>0))),halves:[mean(exits.filter(e=>e.opened<half).map(e=>e.netR)),mean(exits.filter(e=>e.opened>=half).map(e=>e.netR))],
  coin:{mean:mean(coin),low:quantile(coin,.025),high:quantile(coin,.975),beaten:coin.filter(x=>x<net).length/COINS},
  ...(dead.length?{delisted:{trades:dead.length,netR:mean(dead.map(e=>e.netR)),badNetR:mean(worst.filter(e=>e.why==='delisted').map(e=>e.netR)),allBadNetR:mean(worst.map(e=>e.netR))}}:{}),
  totalR:total,dropR:drop,why,skips,symbols:Object.fromEntries(real.map(x=>[x.symbol,{trades:x.events.filter(e=>e.type==='exit').length,netR:mean(x.events.filter(e=>e.type==='exit').map(e=>e.netR)),equity:x.state.equity}])),
  curve:curve.map(x=>+x.toFixed(2)),digest:crypto.createHash('sha256').update(JSON.stringify(exits)).digest('hex')};
}
// Конец торгов из check.jsonl загрузчика: минута последней сделки. Файла нет — ничего не знаем, сделка остаётся открытой.
function endings(folder){
 const file=path.join(folder,'check.jsonl'),out=new Map();
 if(!fs.existsSync(file))return null;
 for(const line of fs.readFileSync(file,'utf8').split('\n').filter(Boolean)){
  const {symbol,ended=null}=JSON.parse(line);
  if(!symbol||out.has(symbol)||ended!==null&&!Number.isSafeInteger(ended))throw Error('Непонятная строка в check.jsonl: '+symbol);
  out.set(symbol,ended);
 }
 return out;
}
function load(folder){
 const ends=endings(folder);
 return fs.readdirSync(folder).filter(f=>f.endsWith('.json')).sort().map(f=>{
  const s=JSON.parse(fs.readFileSync(path.join(folder,f),'utf8'));
  if(s.rows.at(-1)[0]>=CLOSED)throw Error('В данных закрытый период: '+f);
  Market.validate(s.rows,'15m');
  if(s.rows.some(r=>r.length!==6||!Number.isFinite(r[5])||r[5]<0))throw Error('Ошибка оборота: '+f);
  if(!Array.isArray(s.funding)||s.funding.some((r,i)=>!Array.isArray(r)||r.length!==2||
    !Number.isSafeInteger(r[0])||!Number.isFinite(r[1])||Math.abs(r[1])>=1||i&&r[0]<=s.funding[i-1][0]))
   throw Error('Ошибка ставок финансирования: '+f);
  // Поле из JSON монеты не является доказательством снятия.
  delete s.ended;
  if(!ends)return s;
  if(!ends.has(s.symbol))throw Error('В check.jsonl нет монеты '+s.symbol);
  const ended=ends.get(s.symbol),last=s.rows.at(-1)[0];
  if(ended!==null&&!(ended>last&&ended<=last+900000))throw Error('Конец торгов не совпал с последней свечой: '+s.symbol);
  return {...s,ended};
 });
}
module.exports={group,interval,study,load,versions,random};
if(!isMainThread&&workerData?.backtest)parentPort.postMessage(study(workerData.version,load(workerData.folder)));
else if(require.main===module){
 const [folder,target]=process.argv.slice(2),sets=load(folder),queue=versions.map((version,i)=>({version,i})),out=[];
 const next=()=>{const job=queue.shift();if(!job)return;return new Promise((ok,no)=>new Worker(__filename,{workerData:{backtest:true,folder,version:job.version}}).once('message',m=>{out[job.i]=m;ok()}).once('error',no)).then(next)};
 Promise.all([1,2,3,4].map(next)).then(()=>{
  const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
  const result={engine:hash(path.join(__dirname,'trade.js')).slice(0,12),marks:hash(path.join(__dirname,'market.js')).slice(0,12),
   from:Math.min(...sets.map(s=>s.rows[0][0])),to:Math.max(...sets.map(s=>s.rows.at(-1)[0]))+900000,symbols:sets.map(s=>s.symbol),data:Object.fromEntries(sets.map(s=>[s.symbol,hash(path.join(folder,s.symbol+'.json')).slice(0,16)])),coins:COINS,versions:out};
  fs.writeFileSync(target,JSON.stringify(result)+'\n');
  const f=(x,n=3)=>(x>=0?'+':'')+x.toFixed(n);
  console.log('версия     сделок  до расх.  чистый R  [95%]               монетка [95%]        лучше монеток  выигр.  половины');
  for(const v of out)console.log(`${(v.tf+' ×'+v.width+(v.main?' *':'')).padEnd(10)} ${String(v.trades).padStart(6)}  ${f(v.grossR)}   ${f(v.netR)}   [${v.interval.map(x=>f(x)).join(' ')}]   ${f(v.coin.mean)} [${f(v.coin.low)} ${f(v.coin.high)}]  ${(v.coin.beaten*100).toFixed(0).padStart(3)}%   ${(v.wins*100).toFixed(1)}%  ${v.halves.map(x=>f(x)).join(' ')}`);
  for(const v of out)if(v.delisted)console.log(`${v.tf} ×${v.width}: закрыто при снятии монеты ${v.delisted.trades}, в среднем ${f(v.delisted.netR)} R, при плохом исходе ${f(v.delisted.badNetR)} R. Все сделки тогда ${f(v.delisted.allBadNetR)} R вместо ${f(v.netR)} R`);
 });
}
