'use strict';
// Случайные ночи службы: сбои источника и диска, обрывы, команды двух устройств. Правду считает эта программа сама по минутам рынка.
// node night.cjs [историй] [первое зерно] [процессов]. Результат в night.json.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),crypto=require('node:crypto'),{fork}=require('node:child_process');
const Keeper=require(process.env.ENOT_KEEPER||'./keeper.js'),{market,rng}=require('./lesson.cjs'),Trade=require('./trade.js'),{parse}=require('./market.js');
const H=36e5,MIN=6e4,TF='5m',S=5*MIN,T0=Date.UTC(2026,0,5),START=T0+300*S,FAILS=['offline','half','nolines','norates','cutrates','error','hole','short','hang','stale','garbage'];
class Crash extends Error{constructor(){super('обрыв');this.crash=true}}
async function story(seed,cut=null){
 const r=rng(seed*7919+13),pick=a=>a[Math.floor(r()*a.length)],m=market(seed,T0,70*60,.006);m.now=START+Math.floor(r()*60)*MIN;m.stale=10*MIN;
 const f={text:'',full:false,at:cut?cut.at:Infinity,n:0,read:()=>f.text,size:()=>Buffer.byteLength(f.text),cut(n){if(f.full)throw Error('ENOSPC');f.text=Buffer.from(f.text).subarray(0,n).toString()},
  append(t){if(f.off)return void(f.text+=t);if(f.full){f.text+=pick(['',t.slice(0,9),t]);throw Error('ENOSPC')}
   const hit=++f.n===f.at||cut&&f.n===f.at+cut.second;
   if(hit||!cut&&m.now<end&&r()<.004){const part=cut?cut.part:pick([0,1,2]);f.text+=part===0?'':part===1?t.slice(0,Math.floor(t.length/2)):t;throw new Crash()}f.text+=t}};
 const tried=[],bad=[],need=(ok,why)=>{if(!ok&&bad.length<5)bad.push(why)};let k,looks=[],met=[],count={crash:0,fail:0,command:0,full:0},ids=0,asked=0,refused=0;
 // Ответил ли рынок на все вопросы опроса, знает сам рынок, а не служба.
 const get=async route=>{asked++;try{return await m.get(route)}catch(e){refused++;throw e}};
 const make=()=>k=Keeper.open({io:f,get,local:()=>m.now,mono:()=>m.now,engine:'e',source:'учёба',plan:{symbol:'BTCUSDT',tf:TF,risk:.01,refill:false},account:()=>'счёт'});
 // Обрыв возможен и во время восстановления. После него программу запускают снова, иногда не сразу.
 const guard=async fn=>{let fnow=fn;for(let n=0;;n++)try{return await fnow()}catch(e){if(!e.crash)throw e;count.crash++;if(r()<.4)m.now+=Math.floor(r()*r()*30)*MIN;fnow=async()=>{make()};if(n>50)throw e}};
 await guard(async()=>make());
 const end=m.now+(cut?4:12)*H,quiet=end-H;let until=0,fullUntil=0;
 const commands=()=>{
  const v=k.view();if(!v.open)return;const who=pick([{id:'a',role:'owner'},{id:'b',role:'owner'},{id:'c',role:'view'}]),action=pick(['close','close','close','pause','resume','resume',r()<.1?'manual':'pause']);
  const c={id:'номер-'.replace(/[^-]/g,'n')+ ++ids+'-abc',account:r()<.05?'чужой':v.account,action,at:v.now-(r()<.05?2*MIN:0)};
  if(action==='close')Object.assign(c,{deal:v.deal,version:r()<.1?'старая':v.version});if(action==='resume')c.version=v.modeVersion;
  count.command++;const before=f.text;let a;
  // Строка могла записаться целиком до обрыва: тогда команда действует, хотя ответа не было.
  try{a=k.command(who,c)}catch(e){if(e.crash)tried.push({t:m.now,who,c,a:{ok:false,unsure:true},deal:v.deal});throw e}
  tried.push({t:m.now,who,c,a,deal:v.deal});
  if(who.role==='view'||c.account!=='счёт')need(!a.ok,'отказ в праве обойдён');
  if(r()<.4){const b=k.command(who,c);if(!a.unsure&&(a.ok||f.text!==before))need(b.ok===a.ok&&b.why===a.why,'повтор ответил иначе')}
 };
 while(m.now<end){
  m.now+=r()<.01?Math.floor(r()*r()*40)*MIN:Math.floor(20+r()*20)*1000;
  if(m.now>quiet){m.fail='';f.full=false}
  else{
   if(m.fail&&m.now>until)m.fail='';
   if(!cut&&!m.fail&&r()<.004){m.fail=pick(FAILS);until=m.now+Math.floor(r()*r()*90)*MIN;count.fail++}
   if(f.full&&m.now>fullUntil)f.full=false;
   if(!cut&&!f.full&&r()<.001){f.full=true;fullUntil=m.now+Math.floor(r()*20)*MIN;count.full++}
  }
  let live=!m.fail;
  await guard(async()=>{
   if(r()<(cut?.01:.006))commands();
   if(!cut&&r()<.001){k.stop();m.now+=Math.floor(r()*r()*30)*MIN;make()}
   let x;asked=refused=0;try{x=await k.look()}catch(e){if(e.crash&&(!m.fail||Keeper.read(f.text).s.seen===m.now))met.push(m.now);throw e}if(x.ok)looks.push(m.now);if(x.ok||live||m.fail==='half'&&asked>1&&!refused)met.push(m.now);
   const v=k.view();
   if(!v.open)return;
   const last=looks.at(-1);
   need(v.protection==='unknown'||m.now-last<=45000,'защита показана без свежего опроса');
   if(m.now-met.at(-1)>45000)need(!v.steady&&v.gaps.at(-1).to===null,'идущий пропуск не показан');
   if(v.holding&&v.deal===null)need(false,'сделка без номера');
  });
 }
 f.off=true;m.now+=30000;await k.look();m.now+=30000;await k.look();
 const j=Keeper.read(f.text);need(!j.broken&&!j.torn,'журнал испорчен: '+j.broken);
 const v=k.view(),e=j.s.events;need(v.alive&&!v.dead,'не ожил: '+v.dead+v.trouble);
 const from=j.s.open.state.cursor,cur=Math.floor(m.now/S)*S-S;need(j.s.trade.cursor===cur,'свечи не догнаны');
 // Пропуски: каждый настоящий промежуток длиннее 45 секунд виден целиком. Лишнее допустимо, только если минута наблюдения пропала при обрыве или с полным диском.
 // Время до первой записи журнала пропуском не считается: наблюдение ещё не началось.
 met=met.filter(t=>t>=j.s.open.t);
 for(let i=1;i<met.length;i++)if(met[i]-met[i-1]>45000)need(j.s.gaps.some(g=>g.from<=met[i-1]&&g.to>=met[i]),'пропуск скрыт');
 for(const g of j.s.gaps)need(looks.filter(t=>t>g.from&&t<g.to).length<=(count.crash||count.full?6:0),'лишний пропуск');
 // Деньги и сделки заново, по минутам рынка.
 let money=1000,deposited=1000,open=null,plan=null;const used=new Set(),fee=.0007;
 for(const x of e){
  need(x.type!=='refill','автопополнение при запрете');
  if(x.type==='refill'){money+=x.amount;deposited+=x.amount}
  if(x.type==='plan'){need(!open&&!plan,'план поверх сделки');need(!used.has(x.d+' '+x.point),'вторая сделка по точке');used.add(x.d+' '+x.point);need(x.seen-x.t<=12e4,'вход задним числом');plan=x}
  if(x.type==='skip'&&plan&&x.t===plan.t)plan=null;
  if(x.type==='enter'){need(plan&&plan.t===x.t&&x.entry===m.at(x.t),'вход не по плану');plan=null;open=x}
  if(x.type==='exit'){
   need(open&&open.t===x.opened,'лишний выход');if(!open)break;
   let why='',price=0;
   // Стоп и цель внутри одной свечи считаются стопом, как в PROTOCOL.md.
   for(let t=open.t;!why&&t<x.t;t+=S){const b=m.bar(TF,t,x.why==='stas'?Math.min(x.t,t+S):t+S).map(Number),d=open.d,hit=d>0?b[3]<=open.stop:b[2]>=open.stop,goal=d>0?b[2]>=open.target:b[3]<=open.target;if(hit){why='stop';price=open.stop;need(t+S>=x.t,'стоп замечен не в той свече')}else if(goal){why='target';price=open.target;need(t+S>=x.t,'цель замечена не в той свече')}}
   if(x.why==='stas'){need(!why,'закрыто рукой после стопа или цели');need(x.price===m.at(x.t),'цена закрытия выдумана');need(tried.some(q=>q.c.action==='close'&&(q.a.ok||q.a.unsure)&&q.deal===open.t&&q.t<=x.t),'закрыто без команды')}
   else need((x.why==='both'?'stop':x.why)===why&&x.price===price,'выход не тот: '+x.why+' '+why);
   let paid=0;for(let t=Math.floor(open.t/8/H)*8*H+8*H;t+3<=(x.why==='stas'?x.t:x.t-1);t+=8*H){const bar=Math.floor(t/S)*S;if(bar<x.t)paid+=open.d*open.qty*m.at(bar)*m.rate(t)}
   const net=open.d*(x.price-open.entry)*open.qty-fee*(open.entry+x.price)*open.qty-paid;
   need(Math.abs(net-x.net)<1e-7,'деньги не те: '+(net-x.net));money+=net;open=null;
  }
 }
 need(Math.abs(money-j.s.trade.equity)<1e-6&&deposited===j.s.trade.deposited,'счёт не сошёлся');
 need(!!open===!!j.s.trade.pos,'позиция не сошлась');
 // Ни одно решение урока не потеряно: каждое стало планом или отказом с причиной.
 const rows=parse(m.rows(TF,from-250*S,1000),TF,m.now).closed,all=Trade.decisions(rows,1);let points=0;
 for(const [i,list] of all)if(rows[i][0]>from)for(const p of list){points++;need(e.filter(x=>(x.type==='plan'||x.type==='skip'&&x.tag)&&x.t===rows[i][0]+S&&x.d===p.d).length===1,'решение потеряно или задвоено')}
 // Команды. После принятой паузы планов нет до разрешения.
 let mode='auto';const steps=f.text.split('\n').slice(0,-1).map(x=>JSON.parse(x.slice(17)));
 for(const x of steps){if(x.k==='command'&&x.ok&&x.effect&&x.action!=='close')mode=x.action==='resume'?'auto':x.action;if(x.k==='step'&&mode!=='auto')need(!x.events.some(q=>q.type==='plan'),'вход на паузе')}
 for(const q of tried)if(q.a.ok&&q.c.action==='close')need(j.s.trade.pos?.t!==q.deal&&j.s.trade.plan?.bar!==q.deal||m.now-q.t<2*H,'команда «Закрыть» потеряна');
 need(new Set(steps.filter(x=>x.k==='command').map(x=>x.id)).size===steps.filter(x=>x.k==='command').length,'команда исполнена дважды');
 return {bad,points,trades:e.filter(x=>x.type==='exit').length,byHand:e.filter(x=>x.why==='stas'&&x.type==='exit').length,gaps:j.s.gaps.length,...count,writes:f.n};
}
// Отпечаток всего, от чего зависят ночи. check.cjs не пропустит правку без нового прогона.
const engine=()=>crypto.createHash('sha256').update(['keeper.js','source.js','trade.js','account.js','market.js','lesson.cjs','night.cjs'].map(f=>fs.readFileSync(path.join(__dirname,f),'utf8')).join('')).digest('hex').slice(0,12);
module.exports={story,engine};
if(require.main===module&&!process.send){
 const [n=3000,first=1,jobs=os.availableParallelism()]=process.argv.slice(2).map(Number),total={stories:0,broken:0},why={};let left=jobs;
 const eat=x=>{for(const k in x)if(k==='why')for(const w in x.why)why[w]=(why[w]||0)+x.why[w];else total[k]=(total[k]||0)+x[k]};
 for(let i=0;i<jobs;i++)fork(__filename,[n,first,jobs,i]).on('message',eat).on('exit',code=>{
  if(code)process.exitCode=1;if(--left)return;
  console.log(JSON.stringify({engine:engine(),...total,why},null,1));
  if(total.broken)process.exitCode=1;else if(!process.exitCode&&!process.env.ENOT_KEEPER&&n>=3000)fs.writeFileSync(path.join(__dirname,'night.json'),JSON.stringify({engine:engine(),...total})+'\n');
 });
}else if(process.send){
 const [n,first,jobs,me]=process.argv.slice(2).map(Number);
 (async()=>{
  const t={stories:0,broken:0,why:{}},take=(x,seed)=>{t.stories++;if(x.bad.length){t.broken++;for(const w of x.bad){const key=w.replace(/[-\d.e]+$/,'');t.why[key]=(t.why[key]||0)+1}if(t.broken<3)console.log('зерно',seed,x.bad)}for(const k of ['points','trades','byHand','gaps','crash','fail','command','full'])t[k]=(t[k]||0)+x[k]};
  // Обрыв в каждой точке записи тремя способами, затем второй обрыв через одну или две записи.
  if(n>=3000)for(let seed=first;seed<first+2;seed++){const base=await story(seed,{at:Infinity,part:0,second:1});for(let at=1;at<=base.writes;at++)for(const part of [0,1,2]){if((at*3+part)%jobs!==me)continue;for(const second of at%4?[1e9]:[1,2])take(await story(seed,{at,part,second}),seed+':'+at+':'+part+':'+second)}}
  for(let seed=first+me;seed<first+n;seed+=jobs)take(await story(seed),seed);
  process.send(t,()=>process.exit(0));
 })().catch(e=>{console.error(e);process.exit(1)});
}
