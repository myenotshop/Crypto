'use strict';
// node trials.js ПАПКА — испытания виртуального счёта по VIRTUAL.md. Пишет trials.json для экрана и trials.csv со всеми прогонами.
// node trials.js ПАПКА журналы.jsonl — ещё и полные журналы части прогонов для recount.py.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const Market=require('./market.js'),Trade=require('./trade.js'),Virtual=require('./account.js'),B=require('./backtest.js');
const RISKS=[.01,.02],MARKETS=200,SEED=5000,STEPS=240;
// Придуманный рынок без пользы. Шаги мелкие, иначе цена перескакивает стоп: VIRTUAL.md, поправка 1.
function walk(seed,n){
 const r=B.random(seed),a=.004*Math.sqrt(15/STEPS),rows=[];let p=100;
 for(let i=0;i<n;i++){let c=p,h=p,l=p;for(let k=0;k<STEPS;k++){c*=1+(r()-.5)*a;if(c>h)h=c;if(c<l)l=c}rows.push([i*900000,p,h,l,c,1]);p=c}
 return rows;
}
function one(rows,tf,width,risk,at,funding,cursor=-1,stake=0){
 const cfg={...Trade.base,width,risk,stake,leverage:stake?10:1},s=Trade.create(1000,cursor),opt={at,funding};
 const events=Trade.advance(s,rows,tf,cfg,opt);
 events.push(...Trade.finish(s,rows,tf,cfg,opt,'end'));
 const sum=Virtual.summary(events),exits=events.filter(e=>e.type==='exit');
 if(Math.abs(sum.equity-s.equity)>1e-6||sum.deposited!==s.deposited||Math.abs(sum.earned-sum.lost-sum.net)>1e-6)throw Error('Счёт не сошёлся');
 return {sum,events,gross:exits.reduce((a,e)=>a+e.r,0)};
}
// Каждое задание: одна монета истории или один придуманный рынок.
function work(job,emit){
 if(job.symbol){
  const s=JSON.parse(fs.readFileSync(path.join(job.folder,job.symbol+'.json'),'utf8'));
  for(const {tf,width} of B.versions){
   const rows=Market.validate(B.group(s.rows,tf,!!job.ended),tf),at=Trade.decisions(rows,width);
   const cuts=[];rows.forEach((r,i)=>{if(!i||new Date(r[0]).getUTCMonth()!==new Date(rows[i-1][0]).getUTCMonth())cuts.push(i)});cuts.push(rows.length);
   for(const risk of RISKS){
    emit({pack:'history',name:job.symbol,tf,width,risk,from:rows[0][0]},one(rows,tf,width,risk,at,s.funding));
    emit({pack:'fixed',name:job.symbol,tf,width,risk,from:rows[0][0]},one(rows,tf,width,risk,at,s.funding,-1,1000));
    for(let k=0;k+1<cuts.length;k++)emit({pack:'months',name:job.symbol,tf,width,risk,from:rows[cuts[k]][0]},one(rows.slice(0,cuts[k+1]),tf,width,risk,at,s.funding,cuts[k]?rows[cuts[k]-1][0]:-1));
   }
  }
 }else{
  const base=walk(job.seed,96*210);
  for(const tf of ['15m','1h','4h']){const rows=B.group(base,tf),at=Trade.decisions(rows,1);for(const risk of RISKS)emit({pack:'random',name:String(job.seed),tf,width:1,risk,from:0},one(rows,tf,1,risk,at,[]))}
 }
}
const KEYS=['deposited','refills','equity','earned','lost','net','trades','wins','costs','drop','dropShare'];
const round=x=>Math.round(x*1e6)/1e6;
module.exports={one,work};
if(!isMainThread&&workerData?.trials){
 for(const job of workerData.trials)work(job,(run,x)=>parentPort.postMessage({...run,...x.sum,gross:x.gross,events:workerData.keep&&(run.pack!=='months'||run.from===Date.UTC(2025,2,1))&&!(run.pack==='random'&&run.name%20)?x.events.filter(e=>e.type==='exit'||e.type==='refill'):undefined}));
}else if(require.main===module){
 const [folder,journal]=process.argv.slice(2),sets=fs.readdirSync(folder).filter(f=>f.endsWith('.json')).sort().map(f=>f.slice(0,-5));
 // Откажет, если в папке закрытый период. ended: монету сняли с торгов, её последняя неполная свеча уже не изменится.
 const ends=new Map(B.load(folder).map(s=>[s.symbol,s.ended]));
 const jobs=[...sets.map(symbol=>({symbol,folder,ended:ends.get(symbol)})),...Array.from({length:MARKETS},(_,i)=>({seed:SEED+i*7}))],out=[],n=4;
 Promise.all(Array.from({length:n},(_,k)=>new Promise((ok,no)=>new Worker(__filename,{workerData:{trials:jobs.filter((_,i)=>i%n===k),keep:!!journal}}).on('message',m=>out.push(m)).once('error',no).once('exit',ok)))).then(()=>{
  const id=x=>[x.pack,x.name,x.tf,x.width,x.risk,String(x.from).padStart(14,'0')].join();
  out.sort((a,b)=>id(a)<id(b)?-1:1);
  if(journal)fs.writeFileSync(journal,out.filter(x=>x.events).map(x=>JSON.stringify(x)+'\n').join(''));
  fs.writeFileSync(path.join(__dirname,'trials.csv'),['pack,name,tf,width,risk,from,'+KEYS.join(),...out.map(x=>[x.pack,x.name,x.tf,x.width,x.risk,x.from,...KEYS.map(k=>+x[k].toFixed(4))].join())].join('\n')+'\n');
  const packs=[];
  for(const pack of ['history','fixed','months','random'])for(const risk of RISKS){
   const list=out.filter(x=>x.pack===pack&&x.risk===risk),t=Virtual.total(list);
   packs.push({pack,risk,plus:list.filter(x=>x.net>0).length,...Object.fromEntries(Object.entries(t).map(([k,v])=>[k,round(v)]))});
  }
  // На придуманном рынке до расходов пользы быть не может.
  const by=new Map();for(const x of out)if(x.pack==='random'&&x.risk===.01){const m=by.get(x.name)||[0,0];by.set(x.name,[m[0]+x.gross,m[1]+x.trades])}
  const all=[...by.values()],R=all.reduce((a,x)=>a+x[0],0),N=all.reduce((a,x)=>a+x[1],0),mean=R/N,error=Math.sqrt(all.reduce((a,x)=>a+(x[0]-mean*x[1])**2,0))/N;
  const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,f))).digest('hex').slice(0,12);
  fs.writeFileSync(path.join(__dirname,'trials.json'),JSON.stringify({engine:hash('trade.js'),account:hash('account.js'),marks:hash('market.js'),symbols:sets,packs,control:{mean:round(mean),error:round(error)}})+'\n');
  for(const p of packs)console.log(p.pack,p.risk*100+'%','прогонов',p.runs,'внесено',p.deposited,'пополнений',p.refills,'стало',p.equity.toFixed(0),'заработано',p.earned.toFixed(0),'потеряно',p.lost.toFixed(0),'итог',p.net.toFixed(0),(p.netShare*100).toFixed(1)+'%','сделок',p.trades,'в плюсе прогонов',p.plus,'с пополнением',p.broke,'просадка',(p.dropShare*100).toFixed(1)+'%');
  console.log('контроль: до расходов',mean.toFixed(4),'R, ошибка',error.toFixed(4),'отношение',(mean/error).toFixed(2));
  if(Math.abs(mean)>3*error){console.log('НЕ ПРОЙДЕНО: на случайном рынке не может быть пользы');process.exitCode=1}
 });
}
