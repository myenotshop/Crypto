'use strict';
// node exam.cjs ПАПКА — репетиция итоговой проверки по EXAM.md, пишет exam.json для экрана. Настоящую проверку не запускает.
const fs=require('node:fs'),path=require('node:path'),{Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const Market=require('./market.js'),Trade=require('./trade.js'),Drift=require('./drift.js'),B=require('./backtest.js'),E=require('./exam.js'),World=require('./world.js'),{trades,blocks}=require('./drift.cjs');
const BLOCK=28*E.DAY,GRID=[.5,1,1.5,2,2.5,3,4,5,6,7,8,9,10],SPAN=10,RUNS=+process.env.RUNS||1000,FULL=+process.env.FULL||200;
const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
// Точные биномиальные границы, по одной стороне с ошибкой a.
function tail(k,n,p){if(p<=0)return 0;if(p>=1)return 1;let q=0,l=0;for(let i=0;i<=n;i++){if(i>=k)q+=Math.exp(l+i*Math.log(p)+(n-i)*Math.log1p(-p));l+=Math.log((n-i)/(i+1))}return Math.min(1,q)}
function solve(f){let a=0,b=1;for(let i=0;i<50;i++){const m=(a+b)/2;if(f(m))a=m;else b=m}return (a+b)/2}
const atLeast=(k,n,a)=>k===0?0:solve(p=>tail(k,n,p)<a),atMost=(k,n,a)=>k===n?1:solve(p=>1-tail(k+1,n,p)>=a);
// Доводит среднее до нужного: часть убыточных сделок становится на 3 R лучше или часть прибыльных на 3 R хуже.
function better(pool,to){
 const r=pool.flat().map(x=>x.r),d=to-mean(r),p=Math.abs(d)/3/(r.filter(x=>d<0?x>0:x<0).length/r.length);
 if(!(p<=1))throw Error('Такую пользу из этих сделок не сделать.');
 return (x,u)=>(d<0?x>0:x<0)&&u()<p?x+(d<0?-3:3):x;
}
// Итоги спорщиков на каждом сроке за один проход, как их прочитал бы exam.js. yes: ответ «есть» или «есть, но меньше».
function track(list,ends,sides){
 const at=new Map(),slot=t=>at.get(t)||at.set(t,[[],[]]).get(t),b=sides.map(([s,m])=>Drift.bettor(s,m)),out=[],top=sides.map(()=>1);
 for(const x of list){slot(x.opened)[0].push(x.id);slot(x.closed)[1].push(x)}
 let k=0,sum=0,wait=0,low=false;const read=(end,top,wait)=>out.push({end,top,total:sum+wait*Drift.FLOOR,low});
 for(const [t,[open,close]] of [...at].sort((a,b)=>a[0]-b[0])){
  while(k<ends.length&&t>ends[k]){read(b.map(x=>x.worth()),[...top],wait);k++}
  if(k===ends.length)break;
  // Сделка, открытая ровно в конце, в этот срок уже не входит: её залог возвращается в ответ.
  const before=b.map(x=>x.worth());b.forEach(x=>x.open(open));const held=b.map((x,i)=>before[i]-x.worth());
  for(const c of close){sum+=Math.min(c.r,Drift.TOP);low||=c.r<Drift.FLOOR}
  b.forEach((x,i)=>{for(const c of close)x.close(c.id,E.clip(c.r));top[i]=Math.max(top[i],x.worth())});
  // Сделка могла открыться и закрыться в один и тот же миг только по ошибке, поэтому закрытия относятся к прошлым.
  if(t===ends[k]){const end=b.map((x,i)=>x.worth()+held[i]);read(end,end.map((x,i)=>Math.max(top[i],x)),wait-close.length);k++}
  wait+=open.length-close.length;
 }
 for(;k<ends.length;k++)read(b.map(x=>x.worth()),[...top],wait);
 return out;
}
const said=(x,bar)=>x.end[0]>=bar&&x.total>0&&!x.low;
// Простая проверка: сделки считаются независимыми. watch — смотреть после каждой и остановиться на удачной.
function simple(list,ends){
 let n=0,s=0,q=0,seen=false,win=false,k=0;const out=[],read=()=>out.push({once:win,watch:seen});
 for(const x of [...list].sort((a,b)=>a.closed-b.closed)){while(k<ends.length&&x.closed>ends[k]){read();k++}n++;s+=x.r;q+=x.r*x.r;win=n>=30&&s/n>1.645*Math.sqrt((q/n-(s/n)**2)/n);seen||=win}
 for(;k<ends.length;k++)read();
 return out;
}
// Миры на сделках. Склейка кусков по четыре недели сразу по всем монетам.
const WORLDS={
 same:(r,u,k,lift)=>lift(r,u),
 // Каждая пятидесятая сделка, какая — не угадать, кончается на −2,9 R. В среднем ноль, и при каждом входе тоже.
 single:(r,u,k,lift)=>u()<.02?-2.9:lift(r,u),
 // Раз в пятьдесят кусков на −2,9 R кончаются все сделки куска, остальное время чуть лучше нуля. В среднем ноль, но в хорошем куске вход выгоден:
 // условие обещания нарушено, и проверка ошибается чаще. Это её предел, а не пройденный мир.
 rare:(r,u,k,lift,state)=>{if(state.k!==k){state.k=k;state.bad=u()<.02}return state.bad?-2.9:lift(r,u)},
 // Первая половина срока хорошая, вторая настолько же плохая. Срок пять лет.
 fades:(r,u,k,lift,state)=>state[k*BLOCK<2.5*E.YEAR?'up':'down'](r,u)
};
function piece({world,pool,to,claims,ends,seeds}){
 const up=better(pool,world==='rare'||world==='single'?2.9*.02/.98:world==='fades'?.15:to??mean(pool.flat().map(x=>x.r))),down=better(pool,-.15);
 return seeds.map(seed=>{
  const u=B.random(seed),list=[],state={up,down},n=Math.ceil(ends.at(-1)/BLOCK);
  for(let k=0;k<n;k++)for(const x of pool[Math.floor(u()*pool.length)])list.push({id:k+x.id,opened:k*BLOCK+x.opened,closed:k*BLOCK+x.closed,r:WORLDS[world](x.r,u,k,up,state)});
  return {got:track(list,ends,[[-1,0],[1,0],...claims.map(m=>[1,m])]),simple:simple(list,ends)};
 });
}
const pools=(list,first,count)=>blocks(list.map(x=>({id:x.id,opened:x.opened,closed:x.closed,r:x.netR})),first,count);
// Срок: первый, при котором пользу mu замечают не реже чем в 80% историй. Берётся точная нижняя граница.
function term(got,bar,a){for(let k=0;k<GRID.length;k++)if(atLeast(got.filter(x=>said(x.got[k],bar)).length,got.length,a)>=.8)return GRID[k];return null}
// Полный путь на придуманном рынке: история → отбор → протокол → новые свечи → ответ.
const NAMES=['TESTAUSDT','TESTBUSDT','TESTCUSDT'],T0=Date.UTC(2026,0,1),T1=T0+364*E.DAY,START=E.FIRST;
function study(v,sets,first,weeks,seed){
 const cfg={...Trade.base,width:v.width},data=sets.map(s=>{const rows=Market.validate(B.group(s.rows,v.tf),v.tf);return {...s,rows,at:Trade.decisions(rows,v.width)}});
 const exits=flip=>data.flatMap(s=>Trade.advance(Trade.create(),s.rows,v.tf,cfg,{at:s.at,funding:s.funding,flip}).filter(e=>e.type==='exit').map(e=>({id:s.symbol+e.opened,opened:e.opened,closed:e.t,r:e.r,netR:e.netR})));
 const list=exits(null),netR=mean(list.map(x=>x.netR));
 const flips=n=>{let k=0;for(let i=0;i<n;i++){const r=B.random(seed*1000+i);k+=mean(exits(()=>r()<.5).map(x=>x.netR))<netR}return k/n};
 return {tf:v.tf,width:v.width,trades:list.length,netR,interval:B.interval(list,first,weeks,seed),coin:{beaten:0},list,flips};
}
// Монетки дороги: считаются по порядку от лучшей версии, пока не найдётся первая допущенная. Остальные остаются недопущенными.
function choose(all){for(const v of [...all].filter(v=>v.interval[0]>0).sort((a,b)=>b.interval[0]-a.interval[0])){v.coin={beaten:v.flips(20)};if(E.able(v))return v}return null}
// fooled: отбор обманут нарочно, протокол записан на версию без пользы.
const ROUTES={
 none:{was:{},now:{},fooled:false},fooled:{was:{},now:{},fooled:true},
 costs:{was:{pull:.05},now:{pull:.05},fooled:true},
 useful:{was:{pull:.1},now:{pull:.1},fooled:false},
 // Скачки цены через стоп, и одну монету снимают с торгов на середине срока.
 rough:{was:{pull:.1,jump:.02},now:{pull:.1,jump:.02},fooled:false,ends:true},gone:{was:{pull:.1},now:{pull:0},fooled:false}
};
function route({name,seeds}){
 const how=ROUTES[name];
 return seeds.map(seed=>{
  const sets=World.market(NAMES,seed,T0,T1,how.was),all=B.versions.map((v,i)=>study(v,sets,T0,52,seed*10+i)),main=B.versions.findIndex(v=>v.main);
  if(how.fooled)Object.assign(all[main],{netR:.3,interval:[.2,.4],coin:{beaten:1}});
  const good=how.fooled?all[main]:choose(all),out={passed:!!good};
  const freeze=(pick,years)=>E.freeze([],{kind:'rehearsal',history:past(all),pick,terms:E.SIZES.map(mu=>({mu,years:[years]})),start:START,coins:10},T1);
  if(!good){try{freeze(B.versions[main],1);throw Error('Отбор пропустил пустое место.')}catch(e){if(!/Проверять нечего/.test(e.message))throw e}return {...out,answer:'nothing'}}
  // Срок считается по истории самого кандидата, как считался бы для Енота.
  const mu=E.claim(good),pool=pools(good.list,T0,13);
  const years=mu===null?null:how.fooled?2:term(piece({world:'same',pool,to:mu,claims:[],ends:GRID.map(y=>y*E.YEAR),seeds:Array.from({length:100},(_,k)=>seed*1000+k)}),E.need(1),.05);
  if(years===null)return {...out,answer:'long'};
  const log=freeze(good,years),p=log[0].body,fresh=World.market(NAMES,seed+5e5,p.start,p.end,how.now);
  if(how.ends){const s=fresh[0];s.rows.length=Math.floor(s.rows.length/2);s.ended=s.rows.at(-1)[0]+E.M15;s.funding=s.funding.filter(x=>x[0]<s.ended)}
  const r=E.open(memory(log),log[0].id,fresh,p.end);
  return {...out,answer:r.answer,mu,years,net:r.net,trades:r.trades};
 });
}
// Журнал в памяти: репетиции на диск не пишут.
const memory=log=>({read:()=>log,write(x){log=x}});
const past=all=>({engine:E.sha(fs.readFileSync(path.join(__dirname,'trade.js'),'utf8')).slice(0,12),marks:E.sha(fs.readFileSync(path.join(__dirname,'market.js'),'utf8')).slice(0,12),symbols:NAMES,to:T1,versions:all.map(({list,flips,...v})=>v)});
module.exports={atLeast,atMost,better,track,said,simple,past,memory,piece,pools,term,study,route,GRID,NAMES,T0,T1};
if(!isMainThread&&workerData?.exam){for(const {key,fn,...x} of workerData.exam)parentPort.postMessage({key,out:{piece,route}[fn](x)})}
else if(require.main===module){
 const sets=B.load(process.argv[2]).sort((a,b)=>a.symbol<b.symbol?-1:1),first=Math.min(...sets.map(s=>s.rows[0][0])),last=Math.max(...sets.map(s=>s.rows.at(-1)[0])),pool=pools(trades(sets),first,Math.floor((last-first)/BLOCK));
 const jobs=[],ends=GRID.map(y=>y*E.YEAR),split=(key,x,n,step,base)=>{for(let k=0;k<n;k+=step)jobs.push({key,...x,seeds:Array.from({length:Math.min(step,n-k)},(_,i)=>base+k+i)})};
 for(const to of [null,0,...E.SIZES])split('same'+to,{fn:'piece',world:'same',pool,to,claims:to===null?[]:E.SIZES,ends},RUNS,50,1e6);
 for(const world of ['single','fades','rare'])split(world,{fn:'piece',world,pool,to:null,claims:[],ends},RUNS,50,2e6);
 for(const name of Object.keys(ROUTES))split('route-'+name,{fn:'route',name},FULL,10,1);
 const got={},cpus=4;let at=0;
 const work=()=>new Promise((ok,no)=>{const mine=jobs.filter((_,i)=>i%cpus===at);at++;new Worker(__filename,{workerData:{exam:mine}}).on('message',m=>(got[m.key]??=[]).push(...m.out)).once('error',no).once('exit',ok)});
 Promise.all(Array.from({length:cpus},work)).then(()=>{
  const five=GRID.indexOf(5),count=(a,f)=>a.filter(f).length,bad=[];
  // Поправка: все строки с обещанием проверяются вместе.
  const zero=['samenull','same0','single','fades','rare'],a=.05/(zero.length+E.SIZES.length*3+3);
  const falseYes=zero.map(k=>{const g=got[k],n=count(g,x=>said(x.got[five],40)),top=atMost(n,g.length,a),kept=k!=='rare';if(kept&&top>.05)bad.push('ложных «есть» много: '+k);
   return {world:k,kept,runs:g.length,yes:n,most:top,peak:count(g,x=>x.got[five].top[0]>=40),simple:count(g,x=>x.simple[five].once),watch:count(g,x=>x.simple[five].watch),loss:count(g,x=>x.got[five].end[1]>=20)}});
  const terms=E.SIZES.map((mu,i)=>{const g=got['same'+mu],years=[1,2,3].map(n=>term(g,E.need(n),a)),k=GRID.indexOf(years[0]??10);
   return {mu,years,seen:count(g,x=>said(x.got[k],40))/g.length,wrong:count(g,x=>x.got[k].end[2+i]>=20)/g.length,without:count(got.same0,x=>x.got[k].end[2+i]>=20)/got.same0.length}});
  const routes=Object.keys(ROUTES).map(name=>{const g=got['route-'+name],answers={};for(const x of g)answers[x.answer]=(answers[x.answer]||0)+1;return {name,runs:g.length,passed:count(g,x=>x.passed),answers,years:mean(g.filter(x=>x.years).map(x=>x.years)),net:mean(g.filter(x=>x.net!==undefined).map(x=>x.net))}});
  for(const r of routes.filter(x=>['none','fooled','gone'].includes(x.name)))if(atMost((r.answers.yes||0)+(r.answers.less||0),r.runs,a)>.05)bad.push('полный путь ошибся: '+r.name);
  const progress=JSON.parse(fs.readFileSync(path.join(__dirname,'progress.json'),'utf8')),able=progress.versions.filter(E.able),best=[...progress.versions].sort((x,y)=>y.interval[1]-x.interval[1])[0];
  const out={code:E.sha(E.code()),progress:E.sha(progress),runs:RUNS,full:FULL,months:pool.length*28/30.4,today:{able:able.length,tried:progress.versions.length,best:{tf:best.tf,width:best.width,netR:best.netR,interval:best.interval}},falseYes,terms,routes,bad};
  fs.writeFileSync(path.join(__dirname,'exam.json'),JSON.stringify(out)+'\n');
  console.log('сегодня',JSON.stringify(out.today));console.table(falseYes);console.table(terms);console.table(routes.map(x=>({...x,answers:JSON.stringify(x.answers)})));
  if(bad.length){console.log('НЕ ПРОЙДЕНО: '+bad.join('; '));process.exitCode=1}
 });
}
