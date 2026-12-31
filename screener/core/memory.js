'use strict';
// Память похожих сделок. Правила в MEMORY.md. Только советует: сделок не открывает и лимитов не меняет.
const Memory=(()=>{
const T=typeof Trade==='undefined'?require('./trade.js'):Trade,D=typeof Drift==='undefined'?require('./drift.js'):Drift;
const DAY=864e5,NEAR=7*DAY,OLD=365*DAY,LIMIT=1,LEAST=30,WEEKS=10,SPEAK=20,STOP=5,HISTORY=168;
// Четыре числа, известные на закрытии свечи i. d — сторона, stop — цена стопа. null: истории мало.
function features(rows,i,d,stop){
 if(i<HISTORY)return null;
 const c=rows[i][4],a=T.atr(rows,i,14),gap=Math.abs(c-stop);
 let day=0,past=0;
 for(let k=i-HISTORY+1;k<=i;k++)if(k>i-24)day+=rows[k][5];else past+=rows[k][5];
 if(!(a>0&&gap>0&&day>0&&past>0))return null;
 return [Math.log(gap/a),d*(c-rows[i-24][4])/(a*Math.sqrt(24)),d*(c-rows[i-HISTORY][4])/(a*Math.sqrt(HISTORY)),Math.log(day*6/past)];
}
const week=t=>Math.floor((t-4*DAY)/(7*DAY)),key=x=>x.map(v=>+v.toFixed(9)+0).join();
const order=(a,b)=>a.opened-b.opened||(a.id<b.id?-1:1);
// cases: {id,opened,closed,r,x}. Исход неизвестен: r null. Порядок не важен, он задаётся здесь.
function store(cases){
 const ids=new Set();
 for(const c of cases){
  if(typeof c.id!=='string'||!c.id||ids.has(c.id))throw Error('Случай записан дважды или без номера.');
  if(!Number.isSafeInteger(c.opened)||c.r!==null&&!(Number.isFinite(c.r)&&Number.isSafeInteger(c.closed)&&c.closed>c.opened))throw Error('Непонятный случай: '+c.id);
  if(c.x!==null&&!(Array.isArray(c.x)&&c.x.length===4&&c.x.every(Number.isFinite)))throw Error('Непонятные признаки: '+c.id);
  ids.add(c.id);
 }
 return [...cases].sort(order).map(c=>({...c,key:c.x&&key(c.x)}));
}
// Что говорит память о вопросе q={id,opened,x}. list — из store. log: записать судьбу каждого случая.
function recall(list,q,log=false){
 const now=q.opened,out={answer:'unknown',why:'',value:null,weeks:0,chosen:[],left:{self:0,open:0,near:0,old:0,blank:0,copy:0,far:0},...(log?{fate:{}}:{})};
 const drop=(c,why)=>{out.left[why]++;if(log)out.fate[c.id]=why};
 if(!q.x)return {...out,why:'blank'};
 const mine=key(q.x),seen=new Set([mine]),fit=[];
 for(const c of list){
  if(c.id===q.id)drop(c,'self');
  else if(c.r===null||c.closed>=now)drop(c,'open');
  else if(c.opened<now-OLD)drop(c,'old');
  else if(c.closed>now-NEAR)drop(c,'near');
  else if(!c.x)drop(c,'blank');
  else if(seen.has(c.key))drop(c,'copy');
  else{seen.add(c.key);fit.push(c)}
 }
 if(fit.length<LEAST){for(const c of fit)drop(c,'far');return {...out,why:'few'}}
 const n=fit.length,sd=[0,1,2,3].map(k=>{let s=0,q2=0;for(const c of fit)s+=c.x[k];s/=n;for(const c of fit)q2+=(c.x[k]-s)**2;return Math.sqrt(q2/n)});
 const voices=new Map();
 for(const c of fit){
  let far=0;for(let k=0;k<4;k++){const e=c.x[k]-q.x[k];far+=sd[k]>0?(e/sd[k])**2:e?Infinity:0}
  if(!(far<=LIMIT*LIMIT)){drop(c,'far');continue}
  const w=week(c.opened),v=voices.get(w)||voices.set(w,[0,0]).get(w);v[0]+=c.r;v[1]++;
  out.chosen.push({id:c.id,far:Math.sqrt(far),week:w});if(log)out.fate[c.id]='chosen';
 }
 out.chosen.sort((a,b)=>a.far-b.far||(a.id<b.id?-1:1));out.weeks=voices.size;
 if(voices.size<WEEKS)return {...out,why:'few'};
 let s=0;for(const [sum,m] of voices.values())s+=sum/m;
 out.value=s/voices.size;out.answer=out.value>1e-9?'yes':'no';out.why='voices';
 return out;
}
// Право говорить вслух. list: {id,opened,closed,r,answer}. Доказать надо оба: сделки с «да» прибыльны и они лучше сделок с «нет».
// i-му спорщику нужно 20·i·(i+1) монет, поэтому ложных разрешений по каждому из двух вместе не больше 5% за всё время.
function gate(list,from,now=Infinity){
 if(!Number.isSafeInteger(from)||typeof now!=='number'||!(now>=from))throw Error('Непонятное время.');
 store(list.map(x=>({...x,x:null})));
 if(list.some(x=>!['yes','no','unknown'].includes(x.answer)))throw Error('Непонятный ответ памяти.');
 const at=new Map(),slot=t=>at.get(t)||at.set(t,{open:[],close:[]}).get(t),spoken=new Set(),turns=[],byId=(a,b)=>a.id<b.id?-1:1;
 for(const x of list)if(x.opened>=from&&x.opened<=now){slot(x.opened).open.push(x);if(x.r!==null&&x.closed<=now)slot(x.closed).close.push(x)}
 // Счёт одного спорщика: сколько сделок видел и что они принесли.
 const count=b=>({b,sum:0,n:0,mine:new Set(),open(ids){b.open(ids);for(const id of ids)this.mine.add(id)},close(id,r){b.close(id,r);if(this.mine.has(id)){this.sum+=r;this.n++}}});
 let tries=0,proof=[],doubt=null,claim=0,edge=0,broken=false,wait=null,pairs=0;const mate=new Map();
 const begin=t=>{proof=[...proof.slice(-1),{at:t,need:SPEAK*++tries*(tries+1),gain:count(D.bettor(-1,0)),pair:count(D.bettor(-1,0)),rest:count({open(){},close(){}}),won:[false,false]}]};
 const guard=t=>{doubt=[...(doubt||[]).slice(-1),{at:t,gain:count(D.bettor(1,claim)),pair:count(D.bettor(1,edge))}]};
 begin(from);
 const age=t=>{if(doubt)while(t>=doubt.at(-1).at+OLD)guard(doubt.at(-1).at+OLD);else while(t>=proof.at(-1).at+OLD)begin(proof.at(-1).at+OLD)};
 for(const [t,e] of [...at].sort((a,b)=>a[0]-b[0])){
  age(t);e.open.sort(byId);e.close.sort(byId);
  // Решение в момент t не знает того, что закрылось в тот же момент.
  if(doubt)for(const x of e.open)if(x.answer!=='unknown')spoken.add(x.id);
  // Пара: сделка и ближайшая следующая с другим ответом. Ждёт только одна, ставка делается при открытии первой.
  const fresh=[];
  for(const x of e.open){
   if(x.answer==='unknown'||wait?.answer===x.answer)continue;
   if(wait){wait.two[x.answer]=null;mate.set(x.id,wait);wait=null}
   else{wait={id:'пара '+ ++pairs,answer:x.answer,two:{[x.answer]:null}};mate.set(x.id,wait);fresh.push(wait.id)}
  }
  const all=doubt||proof;
  for(const p of all){p.gain.open(e.open.filter(x=>x.answer==='yes').map(x=>x.id));p.pair.open(fresh);p.rest?.open(e.open.filter(x=>x.answer==='no').map(x=>x.id))}
  for(const x of e.close){
   const yes=x.answer==='yes',m=mate.get(x.id);
   // За границей ±3 R счёт неверен. Кроме удачи «да»: её засчитываем как +3.
   if(yes?x.r<D.FLOOR:m&&x.r>D.TOP)broken=true;
   const r=Math.max(D.FLOOR,Math.min(D.TOP,x.r));
   if(yes)for(const p of all)p.gain.close(x.id,r);
   else for(const p of all)p.rest?.close(x.id,r);
   if(m){m.two[x.answer]=r;if(m.two.yes!=null&&m.two.no!=null)for(const p of all)p.pair.close(m.id,(m.two.yes-m.two.no)/2)}
  }
  if(broken){turns.push({t,state:'broken'});doubt=null;break}
  if(doubt){if(doubt.some(p=>p.gain.b.worth()>=STOP||p.pair.b.worth()>=STOP)){turns.push({t,state:'stopped'});doubt=null;proof=[];wait=null;begin(t)}}
  else for(const p of proof){
   p.won=[p.won[0]||p.gain.b.worth()>=p.need,p.won[1]||p.pair.b.worth()>=p.need];
   if(!p.won[0]||!p.won[1])continue;
   claim=p.gain.sum/p.gain.n/2;edge=p.pair.sum/p.pair.n/2;
   // Пары берут не все сделки, поэтому и простое среднее всех «да» должно быть выше среднего всех «нет».
   if(claim>0&&edge>0&&p.gain.sum/p.gain.n>p.rest.sum/p.rest.n){turns.push({t,state:'speaks',claim,edge});wait=null;guard(t);break}
  }
 }
 if(now<Infinity&&!broken)age(now);
 return {state:broken?'broken':doubt?'speaks':turns.length?'stopped':'silent',turns,spoken,tries};
}
return {features,store,recall,gate,week,NEAR,OLD,LIMIT,LEAST,WEEKS,SPEAK,STOP,HISTORY};
})();
if(typeof module!=='undefined')module.exports=Memory;
