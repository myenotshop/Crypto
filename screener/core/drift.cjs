'use strict';
// node drift.cjs ПАПКА — испытания счёта из drift.js по DRIFT.md. Пишет drift.json для экрана. Около шести минут на четырёх ядрах.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const Market=require('./market.js'),Trade=require('./trade.js'),Drift=require('./drift.js'),B=require('./backtest.js');
const BLOCK=28*864e5,YEAR=365*864e5,MONTH=YEAR/12,SPAN=10,RUNS=+process.env.RUNS||400,EDGES=[null,.1,.2,.4];
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
// Все сделки основной версии. coin: с какого момента направление выбирает монетка.
function trades(sets,coin=null,from=Infinity){
 return sets.flatMap(s=>{
  const rows=Market.validate(B.group(s.rows,'1h',!!s.ended),'1h'),cfg={...Trade.base,width:1},state=Trade.create(),opt={at:Trade.decisions(rows,1),funding:s.funding};
  const cut=rows.findIndex(r=>r[0]>=from),head=cut<0?rows:rows.slice(0,cut),list=Trade.advance(state,head,'1h',cfg,opt);
  if(cut>=0)list.push(...Trade.advance(state,rows,'1h',cfg,{...opt,flip:()=>coin()<.5}));
  return list.filter(e=>e.type==='exit').map(e=>({id:s.symbol+e.opened,symbol:s.symbol,opened:e.opened,closed:e.t,r:e.r,netR:e.netR}));
 });
}
// Блоки по 4 недели сразу по всем монетам, в случайном порядке: связь сделок внутри блока сохраняется.
function blocks(list,first,count){const out=Array.from({length:count},()=>[]);for(const x of list){const k=Math.floor((x.opened-first)/BLOCK);if(k<count)out[k].push({...x,opened:x.opened-first-k*BLOCK,closed:x.closed-first-k*BLOCK})}return out}
function series(pool,rnd,years,lift){
 const out=[],n=Math.ceil(years*YEAR/BLOCK);
 for(let k=0;k<n;k++)for(const x of pool[Math.floor(rnd()*pool.length)]){const opened=k*BLOCK+x.opened;out.push({id:k+x.id,opened,closed:k*BLOCK+x.closed,r:lift(x.r,opened)})}
 return out;
}
// Доводит среднюю пользу до нужной: часть стопов становится целями или наоборот. Стоп −1 R, цель +2 R.
const tune=(base,to,rnd)=>to>=base?r=>r<0&&rnd()<(to-base)/(2-base)?2:r:r=>r>0&&rnd()<(base-to)/(base+1)?-1:r;
// Простая проверка для сравнения: последние 100 сделок хуже заявленного на 1,645 ошибки.
function naive(list,mu,sd){const a=[...list].sort((x,y)=>x.closed-y.closed);let s=0;for(let i=0;i<a.length;i++){s+=a[i].r;if(i>=100)s-=a[i-100].r;if(i>=99&&s/100<mu-1.645*sd/10)return true}return false}
function job({kind,edge,seeds,pool,base,sd}){
 return seeds.map(seed=>{
  const rnd=B.random(seed),mu=edge??base,claim={mu,low:mu,from:0},good=tune(base,mu,rnd),gone=tune(base,0,rnd);
  if(kind==='same'){const list=series(pool,rnd,SPAN,good),w=Drift.watch(claim,list);return {alarm:!!w.turns.length,naive:naive(list,mu,sd)}}
  // Год всё верно, потом пользы нет.
  if(kind==='lost'){const list=series(pool,rnd,SPAN+1,(r,t)=>t<YEAR?good(r):gone(r)),t=Drift.watch(claim,list).turns[0]?.t??Infinity;return {early:t<YEAR,wait:(t-YEAR)/MONTH}}
  // Польза на месте: когда впервые можно сказать «держится», за десять лет.
  const {held}=Drift.watch(claim,series(pool,rnd,SPAN,good));return {wait:held===null?Infinity:held/MONTH};
 });
}
module.exports={trades,blocks,series,tune,job};
if(!isMainThread&&workerData?.drift){for(const x of workerData.drift)parentPort.postMessage({name:x.name,out:job(x)})}
else if(require.main===module){
 const sets=B.load(process.argv[2]).sort((a,b)=>a.symbol<b.symbol?-1:1),first=Math.min(...sets.map(s=>s.rows[0][0])),last=Math.max(...sets.map(s=>s.rows.at(-1)[0])),weeks=Math.floor((last-first)/6048e5)+1;
 const all=trades(sets),r=all.map(x=>x.r),base=mean(r),sd=Math.sqrt(mean(r.map(x=>(x-base)**2))),gross=B.interval(all.map(x=>({opened:x.opened,netR:x.r})),first,weeks,1),net=B.interval(all,first,weeks,1);
 const count=Math.floor((last-first)/BLOCK),pools={six:blocks(all,first,count),one:blocks(all.filter(x=>x.symbol==='BTCUSDT'),first,count)};
 const jobs=[],add=(name,x)=>{for(let k=0;k<RUNS;k+=20)jobs.push({name,...x,sd,seeds:Array.from({length:Math.min(20,RUNS-k)},(_,i)=>7e6+k+i)})};
 for(const [p,pool] of Object.entries(pools)){
  const own=mean(pool.flat().map(x=>x.r));
  for(const edge of EDGES)for(const kind of ['same','lost','holds'])add([p,edge??'own',kind].join(),{kind,edge:edge??(p==='one'?Math.max(own,.01):null),pool,base:own});
 }
 const got={},n=4;
 Promise.all(Array.from({length:n},(_,k)=>new Promise((ok,no)=>new Worker(__filename,{workerData:{drift:jobs.filter((_,i)=>i%n===k)}}).on('message',m=>(got[m.name]??=[]).push(...m.out)).once('error',no).once('exit',ok)))).then(()=>{
  const mid=a=>{const s=[...a].sort((x,y)=>x-y),v=s[Math.floor(s.length/2)];return Number.isFinite(v)?+v.toFixed(1):null},share=a=>+(a.filter(Boolean).length/a.length).toFixed(4);
  const table=['six','one'].flatMap(p=>EDGES.map(edge=>{
   const g=k=>got[[p,edge??'own',k].join()],lost=g('lost').filter(x=>!x.early);
   return {pool:p,edge,falseAlarm:share(g('same').map(x=>x.alarm)),naive:share(g('same').map(x=>x.naive)),lostMonths:mid(lost.map(x=>x.wait)),caught:share(lost.map(x=>x.wait<=SPAN*12)),holdsMonths:mid(g('holds').map(x=>x.wait)),held:share(g('holds').map(x=>x.wait<=SPAN*12))};
  }));
  // Репетиция: заявлено по первой половине, следим за второй. Рядом вторая половина с монеткой вместо структуры.
  const half=first+(last-first)/2,early=all.filter(x=>x.opened<half),mu=mean(early.map(x=>x.r)),see=list=>Drift.watch({mu,low:mu,from:half},list),real=see(all);
  const coins=Array.from({length:100},(_,k)=>see(trades(sets,B.random(9000+k),half)));
  const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,f))).digest('hex').slice(0,12);
  const out={drift:hash('drift.js'),engine:hash('trade.js'),marks:hash('market.js'),symbols:sets.map(s=>s.symbol),trades:all.length,months:+((last-first)/MONTH).toFixed(1),runs:RUNS,span:SPAN,gross:{mean:base,interval:gross},net:{mean:mean(all.map(x=>x.netR)),interval:net},
   half:{mu,state:real.state,seen:real.seen,after:mean(all.filter(x=>x.opened>=half).map(x=>x.r)),coins:coins.length,noticed:coins.filter(x=>x.state==='lost').length},table};
  fs.writeFileSync(path.join(__dirname,'drift.json'),JSON.stringify(out)+'\n');
  console.log(JSON.stringify({...out,table:undefined}));console.table(table);
  if(table.some(x=>x.falseAlarm>.05+3*Math.sqrt(.05*.95/RUNS))){console.log('НЕ ПРОЙДЕНО: ложных тревог больше 5%');process.exitCode=1}
 });
}
