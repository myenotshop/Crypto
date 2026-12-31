'use strict';
// node memory.cjs ПАПКА — помогает ли память Еноту. Пишет memory.json. Правила в MEMORY.md, данные готовит history.py months.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const Market=require('./market.js'),Trade=require('./trade.js'),Memory=require('./memory.js'),B=require('./backtest.js'),{blocks,tune}=require('./drift.cjs');
const DAY=864e5,BLOCK=28*DAY,YEAR=365*DAY,MONTH=YEAR/12,SPAN=10,FLIP=3,RUNS=+process.env.RUNS||200,SHUFFLES=+process.env.SHUFFLES||200,EDGES=[.1,.2,.4];
const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
// Сделки основной версии вместе с признаками на закрытии свечи решения.
function cases(sets){
 return sets.flatMap(s=>{
  const rows=Market.validate(B.group(s.rows,'1h',!!s.ended),'1h'),cfg={...Trade.base,width:1},state=Trade.create(),opt={at:Trade.decisions(rows,1),funding:s.funding};
  const list=Trade.advance(state,rows,'1h',cfg,opt);if(s.ended)list.push(...Trade.finish(state,rows,'1h',cfg,opt));
  const index=new Map(rows.map((r,i)=>[r[0],i])),plans=new Map(list.filter(e=>e.type==='plan').map(e=>[e.t,e]));
  return list.filter(e=>e.type==='exit').map(e=>{const p=plans.get(e.opened);return {id:s.symbol+' '+e.opened,symbol:s.symbol,d:e.d,opened:e.opened,closed:e.t,r:e.netR,gross:e.r,x:Memory.features(rows,index.get(e.opened)-1,p.d,p.stop)}});
 }).sort((a,b)=>a.opened-b.opened||(a.id<b.id?-1:1));
}
// Тот же ответ, что Memory.recall для каждой сделки по очереди, но быстро. Совпадение проверяет memory.test.js.
// list по времени входа. Окно ведётся на ходу: случай входит через неделю после выхода и уходит через год после входа.
function shadows(list){
 const n=list.length,names=new Map(),twins=new Set(),none={answer:'unknown',value:null},out=[];
 const same=list.map((c,i)=>{if(!c.x)return -1;const k=c.x.map(v=>+v.toFixed(9)+0).join(),j=names.get(k);if(j===undefined){names.set(k,i);return i}twins.add(j);return j});
 const [a,b,c,d]=[0,1,2,3].map(k=>Float64Array.from(list,x=>x.x?x.x[k]:0)),opened=Float64Array.from(list,x=>x.opened),closed=Float64Array.from(list,x=>x.r===null||!x.x?Infinity:x.closed),r=Float64Array.from(list,x=>x.r??0),wk=Int32Array.from(list,x=>Memory.week(x.opened));
 const entry=[...closed.keys()].filter(i=>closed[i]<Infinity).sort((i,j)=>closed[i]-closed[j]),state=new Uint8Array(n),span=n?wk[n-1]-wk[0]+1:0,sum=new Float64Array(span),cnt=new Int32Array(span),hit=new Int32Array(span);
 // Суммы для разброса. Точка отсчёта — первый случай, чтобы не терять знаки.
 const S=new Float64Array(8),X=[a,b,c,d],add=(j,g)=>{for(let k=0;k<4;k++){const v=X[k][j]-X[k][0];S[k]+=g*v;S[k+4]+=g*v*v}};
 let lo=0,hi=0,e=0,m=0;
 for(let i=0;i<n;i++){
  const now=opened[i];
  while(e<entry.length&&closed[entry[e]]<=now-Memory.NEAR){const j=entry[e++];if(opened[j]>=now-Memory.OLD){state[j]=1;add(j,1);m++;if(j>=hi)hi=j+1}}
  while(opened[lo]<now-Memory.OLD){if(state[lo]){state[lo]=0;add(lo,-1);m--}lo++}
  if(same[i]<0){out.push(none);continue}
  // Копии: в окне остаётся первая по времени, копии самого вопроса выпадают все.
  const gone=[];
  if(twins.size){const used=new Set([same[i]]);for(let j=lo;j<hi;j++)if(state[j]&&(twins.has(same[j])||same[j]===same[i])){if(used.has(same[j])){state[j]=0;add(j,-1);m--;gone.push(j)}else used.add(same[j])}}
  let answer=none;
  if(m>=Memory.LEAST){
   const w=[0,1,2,3].map(k=>{const v=S[k+4]/m-(S[k]/m)**2;return v>1e-12?1/v:1e300}),[w0,w1,w2,w3]=w,L=Memory.LIMIT*Memory.LIMIT,a0=a[i],b0=b[i],c0=c[i],d0=d[i];let h=0;
   for(let j=lo;j<hi;j++){
    if(!state[j])continue;
    let q=a[j]-a0,far=q*q*w0;if(far>L)continue;
    q=b[j]-b0;far+=q*q*w1;if(far>L)continue;
    q=c[j]-c0;far+=q*q*w2;if(far>L)continue;
    q=d[j]-d0;far+=q*q*w3;if(far>L)continue;
    const z=wk[j]-wk[0];if(!cnt[z])hit[h++]=z;sum[z]+=r[j];cnt[z]++;
   }
   let s=0;for(let k=0;k<h;k++){const z=hit[k];s+=sum[z]/cnt[z];sum[z]=0;cnt[z]=0}
   if(h>=Memory.WEEKS){const value=s/h;answer={answer:value>1e-9?'yes':'no',value}}
  }
  for(const j of gone){state[j]=1;add(j,1);m++}
  out.push(answer);
 }
 return out;
}
const judge=list=>{const s=shadows(list);return list.map((c,i)=>({id:c.id,opened:c.opened,closed:c.closed,r:c.r,answer:s[i].answer}))};
const split=list=>{const yes=list.filter(x=>x.answer==='yes').map(x=>x.r),no=list.filter(x=>x.answer==='no').map(x=>x.r);return {yes:yes.length,no:no.length,unknown:list.length-yes.length-no.length,yesR:mean(yes),noR:mean(no),gap:yes.length&&no.length?mean(yes)-mean(no):null}};
// Признаки переставлены внутри недели: исходы недели те же, связь признаков с исходом исчезла.
function shuffle(list,rnd){
 const weeks=new Map(),out=list.map(c=>({...c}));
 list.forEach((c,i)=>{const w=Memory.week(c.opened);(weeks.get(w)||weeks.set(w,[]).get(w)).push(i)});
 for(const ids of weeks.values())for(let k=ids.length-1;k>0;k--){const j=Math.floor(rnd()*(k+1));[out[ids[k]].x,out[ids[j]].x]=[out[ids[j]].x,out[ids[k]].x]}
 return out;
}
// Простая проверка для сравнения: последние 100 сделок с ответом «да» прибыльны на 1,645 ошибки.
function naive(list){const a=list.filter(x=>x.answer==='yes').sort((x,y)=>x.closed-y.closed).map(x=>x.r);let s=0,q=0;for(let i=0;i<a.length;i++){s+=a[i];q+=a[i]**2;if(i>=100){s-=a[i-100];q-=a[i-100]**2}if(i>=99){const m=s/100;if(m>1.645*Math.sqrt((q/100-m*m)/100))return true}}return false}
// Мир из кусков истории. Первый признак решает исход: у половины сделок польза zero+edge, у другой zero−edge.
// kind none: признаки ничего не значат, польза у всех zero. flip: через FLIP лет половины меняются местами.
// Признаки берутся из другого куска: иначе повтор куска выдаёт исход, память узнаёт тот же эпизод по соседним монетам.
// replay: нарочно оставлен этот повтор. Так видно, что ошибка в мирах возможна.
function world({kind,edge,zero},seed,pool,base,mid){
 const rnd=B.random(seed),out=[],n=Math.ceil(SPAN*YEAR/BLOCK),make=new Map(),draw=()=>pool[Math.floor(rnd()*pool.length)];
 const to=m=>make.get(m)||make.set(m,tune(base,m,rnd)).get(m);
 for(let k=0;k<n;k++){
  const body=draw(),face=draw();
  body.forEach((c,i)=>{
   const own=(kind==='replay'?c:face[i%face.length]).x,x=own&&own.map(v=>v+.01*(rnd()-.5)),opened=k*BLOCK+c.opened,up=x&&x[0]>mid,turn=kind==='flip'&&opened>=FLIP*YEAR;
   const flat=kind==='none'||kind==='replay'||!x,gross=to(zero+(flat?0:up!==turn?edge:-edge))(c.gross);
   out.push({id:k+' '+c.id,opened,closed:k*BLOCK+c.closed,r:gross-(c.gross-c.r),x});
  });
 }
 return judge(out.sort((a,b)=>a.opened-b.opened||(a.id<b.id?-1:1)));
}
function job({world:w,seeds,pool,base,mid}){
 return seeds.map(seed=>{
  const list=world(w,seed,pool,base,mid),g=Memory.gate(list,0),on=g.turns.filter(x=>x.state==='speaks').map(x=>x.t),off=g.turns.filter(x=>x.state==='stopped').map(x=>x.t),turn=FLIP*YEAR;
  const said=list.filter(x=>g.spoken.has(x.id)&&x.answer==='yes'),talking=on.filter(t=>t<turn).length>off.filter(t=>t<turn).length;
  return {first:(on[0]??Infinity)/MONTH,stops:off.length,naive:naive(list),share:said.length/list.length,saidR:mean(said.map(x=>x.r)),
   // После переворота: говорил ли в этот момент и через сколько замолчал.
   talking,quiet:talking?((off.find(t=>t>=turn)??Infinity)-turn)/MONTH:null,...split(list)};
 });
}
module.exports={cases,shadows,judge,split,shuffle,world,job,naive};
if(!isMainThread&&workerData?.memory){for(const x of workerData.memory)parentPort.postMessage({k:x.k,out:x.shuffle?x.shuffle.map(seed=>split(judge(shuffle(x.list,B.random(seed)))).gap):job(x)})}
else if(require.main===module){
 const sets=B.load(process.argv[2]).sort((a,b)=>a.symbol<b.symbol?-1:1),first=Math.min(...sets.map(s=>s.rows[0][0])),last=Math.max(...sets.map(s=>s.rows.at(-1)[0])),weeks=Math.floor((last-first)/6048e5)+1;
 const all=cases(sets),list=judge(all),real=split(list),g=Memory.gate(list,first),range=a=>B.interval(list.filter(x=>x.answer===a).map(x=>({opened:x.opened,netR:x.r})),first,weeks,1);
 const count=Math.floor((last-first)/BLOCK),pool=blocks(all,first,count),flat=pool.flat(),base=mean(flat.map(x=>x.gross)),cost=mean(flat.map(x=>x.gross-x.r)),mid=[...flat.filter(x=>x.x).map(x=>x.x[0])].sort((a,b)=>a-b)[Math.floor(flat.filter(x=>x.x).length/2)];
 // zero — средняя польза до расходов. own: как у Енота. even: после расходов ровно ноль. lift: прибыльны все сделки, а память всё равно ничего не знает.
 const worlds=[{name:'own',kind:'none',zero:base,edge:0},{name:'even',kind:'none',zero:cost,edge:0},{name:'lift',kind:'none',zero:cost+.2,edge:0},{name:'replay',kind:'replay',zero:cost,edge:0},...EDGES.flatMap(edge=>[{name:'keep',kind:'keep',zero:cost,edge},{name:'flip',kind:'flip',zero:cost,edge}])];
 const jobs=[];
 worlds.forEach((world,k)=>{for(let i=0;i<RUNS;i+=10)jobs.push({k,world,pool,base,mid,seeds:Array.from({length:Math.min(10,RUNS-i)},(_,j)=>8e6+i+j)})});
 for(let i=0;i<SHUFFLES;i+=10)jobs.push({k:'shuffle',list:all,shuffle:Array.from({length:Math.min(10,SHUFFLES-i)},(_,j)=>9e6+i+j)});
 const got={},n=4;
 Promise.all(Array.from({length:n},(_,k)=>new Promise((ok,no)=>new Worker(__filename,{workerData:{memory:jobs.filter((_,i)=>i%n===k)}}).on('message',m=>(got[m.k]??=[]).push(...m.out)).once('error',no).once('exit',ok)))).then(()=>{
  const mid2=a=>{const s=[...a].sort((x,y)=>x-y),v=s[Math.floor(s.length/2)];return Number.isFinite(v)?+v.toFixed(1):null},share=a=>a.length?+(a.filter(Boolean).length/a.length).toFixed(4):null,num=x=>x===null?null:+x.toFixed(4);
  const table=worlds.map((w,k)=>{const x=got[k],talk=x.filter(y=>y.talking);return {...w,zero:num(w.zero-cost),spoke:share(x.map(y=>y.first<Infinity)),naive:share(x.map(y=>y.naive)),firstMonths:mid2(x.map(y=>y.first)),stops:num(mean(x.map(y=>y.stops))),share:num(mean(x.map(y=>y.share))),yesR:num(mean(x.map(y=>y.yesR??0))),noR:num(mean(x.map(y=>y.noR??0))),talking:share(x.map(y=>y.talking)),quietMonths:w.kind==='flip'?mid2(talk.map(y=>y.quiet)):null}});
  const chance=got.shuffle.sort((a,b)=>a-b),at=q=>num(chance[Math.floor(q*(chance.length-1))]);
  const hash=f=>crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,f))).digest('hex').slice(0,12);
  // На экран идут случаи последнего года и месяц запаса: старше память не берёт. Пример — последняя сделка истории.
  const keep=all.filter(c=>c.opened>=last-YEAR-30*DAY),symbols=sets.map(s=>s.symbol);
  const sample=Memory.recall(Memory.store(all),all.at(-1));
  const out={memory:hash('memory.js'),drift:hash('drift.js'),engine:hash('trade.js'),marks:hash('market.js'),symbols,trades:all.length,months:+((last-first)/MONTH).toFixed(1),until:last+9e5,runs:RUNS,span:SPAN,flip:FLIP,
   real:{...Object.fromEntries(Object.entries(real).map(([k,v])=>[k,num(v)])),yesRange:real.yes?range('yes').map(num):null,noRange:real.no?range('no').map(num):null,state:g.state,tries:g.tries,naive:naive(list)},
   chance:{runs:SHUFFLES,low:at(.025),high:at(.975),beaten:num(mean(chance.map(x=>+(x<real.gap))))},table,
   example:{answer:sample.answer,weeks:sample.weeks,value:num(sample.value),chosen:sample.chosen.length},
   cases:keep.map(c=>[symbols.indexOf(c.symbol),c.d,c.opened/36e5,c.closed/36e5,+c.r.toFixed(3),...(c.x?c.x.map(v=>+v.toFixed(6)):[])])};
  fs.writeFileSync(path.join(__dirname,'memory.json'),JSON.stringify(out)+'\n');
  console.log(JSON.stringify({...out,table:undefined,cases:out.cases.length}));console.table(table);
  if(table.filter(x=>x.kind==='none').some(x=>x.spoke>.05+3*Math.sqrt(.05*.95/RUNS))){console.log('НЕ ПРОЙДЕНО: ложных разрешений больше 5%');process.exitCode=1}
 });
}
