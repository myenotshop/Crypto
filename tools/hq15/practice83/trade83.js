'use strict';
// Э83, условия в spec.md. Опыт на истории: направление по уроку 1 на старшем периоде, вход на младшем.
// node trade83.js ПАПКА_ЦЕН result.json     Движок и структура берутся из screener/core без правок.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const CORE=path.join(__dirname,'../../../screener/core'),Market=require(CORE+'/market.js'),Trade=require(CORE+'/trade.js'),Lesson=require(CORE+'/lesson1.js'),B=require(CORE+'/backtest.js');
const WEEK=7*864e5,COINS=200,BOOT=2000,DAY=864e5;
const PAIRS=[['1d','1h'],['1d','15m'],['4h','1h'],['4h','15m'],['1h','15m']],KINDS=['слом','продолжение'];
const versions=PAIRS.flatMap(([old,young])=>KINDS.map(kind=>({old,young,kind,main:old==='1d'&&young==='15m'&&kind==='слом'})));
// Старшие свечи из М15, только полные, границы UTC. Для 1h и 4h то же, что B.group.
function group(rows,tf){
 if(tf!=='1d')return B.group(rows,tf);
 const out=[];
 for(let i=rows.findIndex(r=>r[0]%DAY===0);i>=0&&i+96<=rows.length;i+=96){
  let h=-Infinity,l=Infinity,v=0;for(let k=i;k<i+96;k++){h=Math.max(h,rows[k][2]);l=Math.min(l,rows[k][3]);v+=rows[k][5]}
  out.push([rows[i][0],rows[i][1],h,l,rows[i+95][4],v]);
 }
 return out;
}
// Что Енот говорит на закрытии каждой свечи и какие события случились.
function read(rows){
 const enot=new Lesson.Enot(),say=[],events=[];
 rows.forEach((bar,i)=>{
  const n=enot.main.log.length;enot.add(bar);const s=enot.say();say.push([s.direction,s.why,s.plain]);
  for(const e of enot.main.log.slice(n)){
   if(e.kind!=='слом'&&e.kind!=='продолжение')continue;
   // В записи о сломе side ещё прежняя, новый ход идёт в другую сторону от base.
   const cut=e.kind==='слом',p=cut?e.base:e;
   events.push({i,kind:e.kind,d:cut?-e.side:e.side,k:p.k,p:p.price,clear:enot.main.sure&&!s.doubt.length,before:say[i-1]?.[2]||0});
  }
 });
 return {rows,say,events};
}
// Номер последней старшей свечи, закрытой не позже закрытия каждой младшей; -1, если такой нет.
function seen(young,old,yf,of){
 let k=-1;return young.map(r=>{const now=Market.next(r[0],yf);while(k+1<old.length&&Market.next(old[k+1][0],of)<=now)k++;return k});
}
const FILTERS={along:(s,d)=>s===d,against:(s,d)=>s===-d,any:()=>true,strict:(s,d,before)=>s===d&&before===-d};
// Решения для Trade.advance. other: почему нет, если нет.
function decisions(young,old,v,filter='along'){
 const at=new Map(),last=seen(young.rows,old.rows,v.young,v.old);
 for(const e of young.events){
  if(e.kind!==v.kind)continue;
  const s=last[e.i]<0?[0]:old.say[last[e.i]];
  const fine=e.clear&&FILTERS[filter](s[0],e.d,e.before);
  at.set(e.i,[{d:e.d,p:e.p,t:young.rows[e.k][0],tag:e.kind,other:fine?'да':!e.clear?'младший: спорно или не складывался':s[0]?'старший против':'старший ждёт',trend:fine}]);
 }
 return at;
}
const sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>a.length?sum(a)/a.length:null;
const quantile=(a,q)=>{const s=[...a].sort((x,y)=>x-y),k=(s.length-1)*q,i=Math.floor(k);return s[i]+((s[i+1]??s[i])-s[i])*(k-i)};
// Разница средних A − B: одни и те же недели для обоих рядов.
// Вывод по порядку из поправки 2 к условиям.
function verdict(a){
 const both=k=>a.coin[k]>=.95&&a.same[k]>=.95;
 if(a.trades<100)return 'Мало сделок';
 if(a.interval[1]<0)return 'Теряет'+(both('grossBeaten')?', до расходов лучше монеток':', до расходов не лучше монеток');
 if(a.interval[0]>0&&both('beaten'))return 'Повод проверить на других данных';
 return both('grossBeaten')?'Направление что-то даёт, расходы съедают':'Не видно';
}
function gap(a,b,key,first,weeks,seed){
 const tally=list=>{const n=new Float64Array(weeks),r=new Float64Array(weeks);for(const x of list){const w=Math.floor((x.opened-first)/WEEK);n[w]++;r[w]+=x[key]}return [n,r]};
 const [an,ar]=tally(a),[bn,br]=tally(b),rnd=B.random(seed),out=[];
 for(let k=0;k<BOOT;k++){
  let p=0,q=0,s=0,t=0;
  for(let j=0;j<weeks;j+=4){const from=Math.floor(rnd()*weeks);for(let z=0;z<4;z++){const w=(from+z)%weeks;p+=an[w];q+=ar[w];s+=bn[w];t+=br[w]}}
  if(p&&s)out.push(q/p-t/s);
 }
 return [quantile(out,.025),quantile(out,.975)];
}
// sets: [{symbol,rows,at,funding}]. Те же формулы, что study в backtest.js, это сверяется на простых точках.
function study(sets,tf,{seed,coins=COINS,cfg=Trade.base}){
 const first=sets[0].rows[0][0],last=sets[0].rows.at(-1)[0],weeks=Math.floor((last-first)/WEEK)+1,half=first+(last-first)/2;
 const run=(flip,at)=>sets.map(s=>{const state=Trade.create();return {state,symbol:s.symbol,s,events:Trade.advance(state,s.rows,tf,cfg,{at:at?at(s):s.at,funding:s.funding,flip})}});
 const real=run(null),exits=real.flatMap(x=>x.events.filter(e=>e.type==='exit').map(e=>({...e,symbol:x.symbol}))).sort((a,b)=>a.t-b.t);
 const why={},skips={},nets=exits.map(e=>e.netR),gross=exits.map(e=>e.r),net=mean(nets),grossR=mean(gross),coin=[],coinGross=[];
 for(const x of real)for(const e of x.events){if(e.type==='exit')why[e.why]=(why[e.why]||0)+1;if(e.type==='skip'){const k=e.why==='trend'?e.other:e.why;skips[k]=(skips[k]||0)+1}}
 for(let k=0;k<coins;k++){const r=B.random(seed*1e4+k),out=run(()=>r()<.5).flatMap(x=>x.events.filter(e=>e.type==='exit'));coin.push(mean(out.map(e=>e.netR)));coinGross.push(mean(out.map(e=>e.r)))}
 // Монетка с той же долей лонгов по каждой монете. Движок спрашивает сторону сразу после решения, поэтому помним последнее.
 const share=new Map(sets.map(s=>[s.symbol,mean(exits.filter(e=>e.symbol===s.symbol).map(e=>+(e.d>0)))??.5])),same=[],sameGross=[];
 for(let k=0;k<coins;k++){
  const r=B.random(seed*1e4+5000+k);let now,p;
  const out=run(()=>(r()<p?1:-1)!==now,s=>({get:i=>{const x=s.at.get(i);if(x){now=x[0].d;p=share.get(s.symbol)}return x}})).flatMap(x=>x.events.filter(e=>e.type==='exit'));
  same.push(mean(out.map(e=>e.netR)));sameGross.push(mean(out.map(e=>e.r)));
 }
 // Открытые в конце: оценка по последней цене, в средние не входят.
 const left=real.filter(x=>x.state.pos).map(x=>{const q=x.state.pos,c=x.s.rows.at(-1)[4];return +(q.d*(c-q.entry)/q.risk).toFixed(3)});
 const money=k=>sum(exits.map(k));
 return {trades:exits.length,open:real.filter(x=>x.state.pos).length,netR:net,interval:B.interval(exits,first,weeks,seed),grossR,
  grossInterval:B.interval(exits.map(e=>({...e,netR:e.r})),first,weeks,seed),
  costR:mean(exits.map(e=>e.costs/(Math.abs(e.entry-e.stop)*e.qty))),fundingR:mean(exits.map(e=>e.funding/(Math.abs(e.entry-e.stop)*e.qty))),
  wins:mean(exits.map(e=>+(e.net>0))),halves:[mean(exits.filter(e=>e.opened<half).map(e=>e.netR)),mean(exits.filter(e=>e.opened>=half).map(e=>e.netR))],
  ...(coins?{coin:{mean:mean(coin),low:quantile(coin,.025),high:quantile(coin,.975),beaten:coin.filter(x=>x<net).length/coins,grossMean:mean(coinGross),grossBeaten:coinGross.filter(x=>x<grossR).length/coins},
   same:{longs:mean(exits.map(e=>+(e.d>0))),mean:mean(same),beaten:same.filter(x=>x<net).length/coins,grossMean:mean(sameGross),grossBeaten:sameGross.filter(x=>x<grossR).length/coins}}:{}),
  left,days:mean(exits.map(e=>(e.t-e.opened)/DAY)),
  usdt:{earned:money(e=>Math.max(0,e.net)),lost:money(e=>Math.max(0,-e.net)),gross:money(e=>e.gross),costs:money(e=>e.costs),funding:money(e=>e.funding||0),net:money(e=>e.net)},
  why,skips,symbols:Object.fromEntries(real.map(x=>[x.symbol,{trades:x.events.filter(e=>e.type==='exit').length,netR:mean(x.events.filter(e=>e.type==='exit').map(e=>e.netR)),equity:x.state.equity}])),
  digest:crypto.createHash('sha256').update(JSON.stringify(exits)).digest('hex').slice(0,16),exits};
}
// Одна младшая шкала целиком: все версии на ней, простые точки, разницы.
function job(folder,young,opt={}){
 const sets=B.load(folder).map(s=>({...s,rows:s.rows.filter(r=>r[0]>=(opt.from||0))})),list=versions.map((v,n)=>({...v,n})).filter(v=>v.young===young);
 const frames=[young,...new Set(list.map(v=>v.old))],data=sets.map(s=>({symbol:s.symbol,funding:s.funding,...Object.fromEntries(frames.map(f=>[f,read(Market.validate(group(s.rows,f),f))]))}));
 const plain=study(data.map(s=>({...s,rows:s[young].rows,at:Trade.decisions(s[young].rows,1)})),young,{seed:830,coins:0});
 const first=data[0][young].rows[0][0],weeks=Math.floor((data[0][young].rows.at(-1)[0]-first)/WEEK)+1,out=[];
 for(const v of list){
  const make=(filter,coins)=>study(data.map(s=>({...s,rows:s[young].rows,at:decisions(s[young],s[v.old],v,filter)})),young,{seed:831+v.n,coins});
  const along=make('along',opt.coins??COINS),against=make('against',0),any=make('any',0),strip=({exits,...x})=>x;
  out.push({...v,along:strip(along),against:strip(against),any:strip(any),
   gapPlain:[along.netR-plain.netR,...gap(along.exits,plain.exits,'netR',first,weeks,900+v.n)],gapPlainGross:[along.grossR-plain.grossR,...gap(along.exits,plain.exits,'r',first,weeks,900+v.n)],
   gapAgainst:[along.grossR-against.grossR,...gap(along.exits,against.exits,'r',first,weeks,920+v.n)],
   ...(v.main?{strict:strip(make('strict',0)),list:along.exits.map(e=>[e.symbol,new Date(e.opened).toISOString().slice(0,16),e.d,e.entry,e.stop,e.target,new Date(e.t).toISOString().slice(0,16),e.price,e.why,+e.r.toFixed(4),+e.netR.toFixed(4)])}:{})});
 }
 const {exits,...p}=plain;
 return {versions:out,plain:{young,...p},senior:Object.fromEntries(frames.slice(1).map(f=>[f,data.map(s=>[s.symbol,mean(s[f].say.map(x=>+(x[0]!==0)))])]))};
}
module.exports={group,read,seen,decisions,study,gap,verdict,job,versions,FILTERS};
if(!isMainThread&&workerData?.e83)parentPort.postMessage(job(workerData.folder,workerData.young,workerData.opt));
else if(require.main===module){
 const [folder,target,from]=process.argv.slice(2),opt=from?{from:Date.parse(from+'T00:00Z'),coins:0}:{};
 Promise.all(['1h','15m'].map(young=>new Promise((ok,no)=>new Worker(__filename,{workerData:{e83:true,folder,young,opt}}).once('message',ok).once('error',no)))).then(parts=>{
  const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex').slice(0,12);
  const all=parts.flatMap(p=>p.versions).sort((a,b)=>a.n-b.n),main=all.find(v=>v.main),trades=main.list;delete main.list;if(main.along.coin)main.verdict=verdict(main.along);
  fs.writeFileSync(target,JSON.stringify({engine:hash(CORE+'/trade.js'),marks:hash(CORE+'/market.js'),lesson:hash(CORE+'/lesson1.js'),code:hash(__filename),from:from||null,versions:all,plain:parts.map(p=>p.plain),senior:Object.assign({},...parts.map(p=>p.senior))},null,1)+'\n');
  if(!from)fs.writeFileSync(target.replace(/\.json$/,'-main.csv'),['монета,вход,сторона,цена,стоп,цель,выход,цена выхода,почему,R до расходов,R после',...trades.map(t=>t.join())].join('\n')+'\n');
  const f=(x,n=3)=>x==null?'—':(x>=0?'+':'')+x.toFixed(n);
  for(const v of all){const a=v.along;console.log(`${v.main?'*':' '} ${v.old}→${v.young} ${v.kind.padEnd(11)} сделок ${String(a.trades).padStart(5)}  до ${f(a.grossR)}  после ${f(a.netR)} [${a.interval.map(x=>f(x)).join(' ')}]${a.coin?`  монетка ${f(a.coin.mean)} лучше ${(a.coin.beaten*100).toFixed(0)}% (до расх. ${(a.coin.grossBeaten*100).toFixed(0)}%)`:''}  против ${f(v.against.grossR)}/${v.against.trades}  без ${f(v.any.grossR)}/${v.any.trades}  −точки ${v.gapPlain.map(x=>f(x)).join(' ')}  USDT ${f(a.usdt.net,0)}`)}
  if(main.verdict)console.log('  вывод по главной:',main.verdict,'· монетка с той же долей лонгов: до',main.along.same.grossBeaten,'после',main.along.same.beaten,'· строгое чтение',main.strict.trades,f(main.strict.grossR),f(main.strict.netR));
  for(const p of parts)console.log('  простые точки',p.plain.young,'сделок',p.plain.trades,'до',f(p.plain.grossR),'после',f(p.plain.netR),'USDT',f(p.plain.usdt.net,0));
 });
}
