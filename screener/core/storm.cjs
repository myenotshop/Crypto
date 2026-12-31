'use strict';
// node storm.cjs [случайных] [шаг второго обрыва] — обрывы в каждой точке каждого сценария, два подряд, и случайные сбои. Пишет guard.json для экрана.
// Правду знает имитация биржи. Нарушение любого условия из GUARD.md останавливает проверку.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{Worker,isMainThread,parentPort,workerData}=require('node:worker_threads');
const Guard=require(process.env.GUARD||'./guard.js');
class Crash extends Error{}
// Сценарий: подготовка биржи и шаги. Цена 1000, стоп 950, цели нет. calm: при одном обрыве тревоги быть не должно.
const enter=(idea='A',qty=100)=>['enter',idea,qty],tick=['tick'];
const SCENES=[
 {name:'Вход, стоп сработал',calm:true,steps:[enter(),tick,['move',940],tick]},
 {name:'Вход частями, поздний остаток',calm:true,set:{share:{entry:[.4]}},steps:[enter(),tick,['more','entry',30],tick,['more','entry',30],tick,['move',940],tick]},
 {name:'Остаток входа не исполнился',calm:true,set:{share:{entry:[.4]}},steps:[enter(),tick,['wait',6000],tick,['move',940],tick]},
 {name:'Биржа сняла стоп',calm:true,steps:[enter(),tick,['cancel','stop','system'],tick]},
 {name:'Стоп снят, цена уже за ним',steps:[enter(),tick,['cancel','stop','system'],['move',930],tick]},
 {name:'Стоп дважды отклонён, выход частями',set:{refuse:{stop:['system','system']},share:{exit:[.4]}},steps:[enter(),tick]},
 {name:'Выход не прошёл дважды',set:{refuse:{stop:['system','system']},share:{exit:[.4,.5]}},steps:[enter(),tick]},
 {name:'Причина снятия стопа неизвестна',steps:[enter(),tick,['cancel','stop','unknown'],tick,['stas','close'],tick,['stas','resume'],enter('B'),tick]},
 {name:'Пауза, стоп снят',calm:true,steps:[enter(),tick,['stas','pause'],['cancel','stop','system'],tick,enter('B')]},
 {name:'Беру управление, стоп снят',steps:[enter(),tick,['stas','manual'],['cancel','stop','system'],tick,['enot','close'],tick,['stas','pause'],tick]},
 {name:'Беру управление, Стас закрывает',steps:[enter(),tick,['stas','manual'],['stas','close'],tick]},
 {name:'Стас закрывает с двух устройств',calm:true,steps:[enter(),tick,['stas','close'],['stas','close'],tick,['stas','close'],tick,enter('A'),enter('B'),tick]},
 {name:'Закрытие частями, причина неизвестна',set:{share:{exit:[.4]},after:{exit:['unknown']}},steps:[enter(),tick,['stas','close'],tick]},
 {name:'Закрытие и стоп одновременно',calm:true,steps:[enter(),tick,['stas','close'],['move',940],tick]},
 {name:'Закрытие при недошедшем остатке входа',calm:true,set:{share:{entry:[.4]}},steps:[enter(),['stas','close'],['more','entry',20],tick]},
 {name:'Чужая сделка на счёте',steps:[enter(),tick,['alien',-1,30],tick,['stas','close'],tick,['alien',-1,70],tick]},
 {name:'Две сделки подряд',calm:true,steps:[enter(),tick,['enot','close'],tick,enter('A'),enter('B'),tick,['move',940],tick]},
 {name:'Исполнения дважды и не по порядку',calm:true,set:{share:{entry:[.3]}},steps:[enter(),['more','entry',30],['more','entry',40],['push',[2,0,2,1,0]],tick,['move',940],['push',[3,3,0]],tick]},
 {name:'Отмена остатка входа не проходит',set:{share:{entry:[.4]},stuck:99},steps:[enter(),['stas','pause'],tick]},
 {name:'Закрывают оба, Стас берёт управление',steps:[enter(),tick,['enot','close'],['stas','close'],['stas','manual'],tick]},
 {name:'Стас сам закрыл на бирже',steps:[enter(),tick,['alien',-1,100],tick,['stas','resume'],enter('B'),tick,enter('B'),tick]},
 {name:'Стоп сняли, позицию закрыли руками',steps:[enter(),tick,['cancel','stop','user'],tick,['alien',-1,100],tick,['stas','resume'],enter('B'),tick]},
 {name:'Стас изменил стоп',steps:[enter(),tick,['alter',10],tick,['stas','close'],tick]},
];
const POINTS={append:['before','half','after'],send:['before','after'],look:['before','after'],cut:['before','after']};
const FAULTS={append:['full'],send:['lostRequest','lostAnswer','slow','tooSlow'],look:['lost','stale','old','partial'],cut:[]};
// plan: что случится на действии с этим номером. Например {17:'crash:after',30:'lostAnswer'}.
function run(scene,side,plan={},pick=null){
 const v=Guard.venue(1000),P=p=>side>0?p:2000-p;
 Object.assign(v,JSON.parse(JSON.stringify(scene.set||{})));for(const k of ['share','refuse','after'])v[k]||={};
 const w={v,text:'',ops:[],sent:[],flight:[],lost:[],must:true,snap:null,history:[],manual:false,stasClose:false,asked:false,dead:false,alien:false,crashes:0,faults:0,size:{},log:[]};
 const bad=why=>{throw Error(scene.name+(side>0?' · лонг':' · шорт')+' · '+why+' · '+JSON.stringify(plan))};
 const land=()=>{w.flight=w.flight.filter(f=>{if(f.when>v.now)return true;v.take(f.cmd);return false})};
 const sleep=ms=>{for(const t of [...w.flight.map(f=>f.when).filter(t=>t<=v.now+ms).sort((a,b)=>a-b),v.now+ms]){v.now=Math.max(v.now,t);land()}};
 function truth(){
  const by={};for(const o of v.orders)if(o.kind==='entry')by[o.idea]=(by[o.idea]||0)+1;
  for(const k in by)if(by[k]>1)bad('два входа по одной идее');
  if(!w.alien&&(v.qty*side<0||Math.abs(v.qty)>100))bad('позиция перевёрнута или больше заказанной: '+v.qty);
 }
 function point(type,act,note=''){
  const i=w.ops.length;w.ops.push(type);
  let what=plan[i];if(what===undefined&&pick)what=pick(type,i);
  if(what?.startsWith('crash:')){w.crashes++;const at=what.slice(6);if(at==='after'&&type==='append'&&/"kind":"stop"/.test(note)||at==='before'&&type==='send'&&/"kind":"stop"/.test(note))w.unsent=true;if(at==='half')act('half');if(at==='after')try{act()}catch(e){if(e instanceof Crash)throw e}truth();throw new Crash()}
  if(what)w.faults++;
  const r=act(what);truth();return r;
 }
 const err=k=>Object.assign(Error(k),{[k]:true});
 const io={now:()=>v.now,read:()=>w.text,
  cut:n=>point('cut',()=>{w.text=w.text.slice(0,n)}),
  append:l=>point('append',f=>{if(f==='full'){w.dead=true;throw err('full')}w.text+=f==='half'?l.slice(0,l.length>>1):l},l),
  look:()=>point('look',f=>{
   v.now+=10;land();
   if(f==='lost')throw err('lost');
   const x=v.look(),see=y=>{w.snap={qty:y.qty,covered:y.orders.filter(o=>o.kind==='stop'&&o.status==='live').reduce((a,o)=>a+o.qty-o.done,0)};w.must=false;return y};
   // Прошлый снимок моложе секунды — обычная задержка сети, он годится. Старше — не годится.
   const past=w.history.findLast(h=>f==='stale'||f==='old'&&h.at<v.now-1100);
   if(past){const y=JSON.parse(past.text);return y.at>=v.now-1010?see(y):y}
   if(f==='partial')return {...x,complete:false,fills:x.fills.slice(1),orders:[]};
   w.history.push({at:v.now,text:JSON.stringify(x)});return see(x);
  }),
  send:c=>{
   if(w.must)bad('команда до сверки');
   if(w.dead)bad('команда при неисправном журнале');
   if(c.kind==='exit'&&!w.asked&&v.covered()>=Math.abs(v.qty)&&v.qty)bad('выход без причины');
   if(c.type==='place'&&w.lost.some(x=>x.type==='place'&&v.now-x.at<=Guard.WINDOW&&!v.orders.some(o=>o.id===x.id)))bad('новая заявка, пока судьба прежней неизвестна');
   if(w.manual&&!(w.stasClose&&c.kind==='exit'))bad('команда Енота после «Беру управление»');
   if(!w.text.split('\n').slice(-3).some(l=>l.includes(c.type==='place'?c.id:c.target))&&c.type==='place')bad('отправка без записи в журнале');
   return point('send',f=>{
    w.sent.push(c);if(c.kind==='entry')w.asked=false;
    if(f==='lostRequest'||f==='slow'||f==='tooSlow'){if(f!=='lostRequest')w.flight.push({cmd:{...c},when:v.now+(f==='slow'?3000:9000)});w.lost.push(c);w.must=true;throw err('lost')}
    const a=v.take(c);if(f==='lostAnswer'){w.lost.push(c);w.must=true;throw err('lost')}
    return a;
   },JSON.stringify(c));
  }};
 let g=null;
 const boot=()=>{for(let i=0;;i++){w.must=true;w.dead=false;try{g=Guard.start(io);return}catch(e){if(!(e instanceof Crash))throw e;if(i>50)bad('не запускается')}}};
 // Обрыв посреди шага: новый запуск и тот же шаг ещё раз, как сделали бы человек или Енот, не увидевшие ответа.
 const live=fn=>{for(let i=0;i<60;i++)try{const r=fn();seen();return r}catch(e){if(!(e instanceof Crash))throw e;sleep(200);boot();seen()}bad('бесконечные обрывы')};
 function seen(){
  const x=g.view();
  if(!x.sync){if(x.protection==='ok'||x.protection==='lost'||x.canEnter)bad('уверенность без сверки');return x}
  if(x.qty!==w.snap.qty)bad('остаток не тот, что в сверке');
  if(x.protection==='ok'&&w.snap.covered<Math.abs(w.snap.qty))bad('защита показана, а на бирже её не было');
  if(x.protection==='none'&&w.snap.qty)bad('позиция не видна');
  if(x.canEnter&&(w.snap.qty||w.snap.covered||x.alarm||w.manual))bad('вход разрешён зря');
  return x;
 }
 const settle=n=>{for(let i=0;i<n;i++){if(g.view().alarm==='Журнал не пишется.')live(boot);if(!live(()=>g.tick()))break}};
 const steps={
  enter:(idea,qty)=>{live(()=>g.enter(idea,{side,qty,stop:P(950)}))},
  tick:()=>settle(12),wait:ms=>sleep(ms),
  move:p=>{v.move(P(p));truth()},more:(kind,q)=>{v.more(kind,q);truth()},cancel:(kind,reason)=>v.cancel(kind,reason),
  alien:(d,q)=>{w.alien=true;v.alien(d*side,q)},
  alter:p=>{for(const o of v.orders)if(o.kind==='stop'&&o.status==='live')o.price=side>0?p:2000-p},
  push:list=>{for(const i of list)if(v.fills[i])live(()=>g.receive({...v.fills[i]}))},
  stas:action=>{const r=live(()=>{const x=g.view();return g.command('stas',action,{version:action==='resume'?x.modeVersion:x.version})});if(r.ok&&action==='manual')w.manual=true;if(r.ok&&action==='close')w.stasClose=true;if(r.ok&&action==='close')w.asked=true},
  enot:action=>{const r=live(()=>g.command('enot',action,{version:g.view().version}));if(r.ok)w.asked=true;if(w.manual&&r.ok)bad('Енот получил право после «Беру управление»')},
 };
 boot();seen();
 for(const [k,...a] of scene.steps){steps[k](...a);sleep(100)}
 // Сбои кончились: всё обязано сойтись либо показать причину.
 plan={...plan};pick=null;for(const k in plan)if(+k>=w.ops.length)delete plan[k];
 for(let i=0;i<24;i++){sleep(1000);settle(6)}
 const x=seen(),real={qty:v.qty,cash:v.cash};
 if(x.alarm.startsWith('Противоречие')||x.alarm.includes('снимке')||x.alarm.includes('сумме'))bad('ложное противоречие: '+x.alarm);
 if(!x.sync)bad('не сошлось: '+x.why);
 if(x.qty!==real.qty||x.cash!==real.cash)bad('деньги или остаток не равны бирже');
 if(x.qty&&x.protection!=='ok'&&!x.alarm)bad('позиция без защиты и без тревоги');
 if(x.qty&&!w.text.slice(w.text.lastIndexOf('"kind":"entry"')).includes('"kind":"stop"')&&!w.manual&&!x.foreign)bad('стоп даже не пробовали поставить');
 if(w.manual&&w.stasClose&&x.qty&&!x.foreign&&!x.alarm&&!w.sent.some(c=>c.kind==='exit'))bad('нажатие Стаса пропало');
 if(x.closing&&x.qty&&!x.alarm)bad('закрытие застряло молча');
 if(!x.qty&&!x.canEnter&&!x.why)bad('вход закрыт без причины');
 if(!x.qty&&x.open&&!w.manual&&!w.alien&&!x.foreign)bad('заявка осталась после закрытия');
 // Обрыв между записью и отправкой стопа тратит попытку и оставляет позицию без стопа на 5 секунд, тревога там законна.
 if(scene.calm&&!w.faults&&!w.unsent&&w.crashes<2&&(x.alarm||x.qty&&x.protection!=='ok'))bad('лишняя тревога: '+x.alarm);
 return {w,x,real};
}
// Все одиночные события сценария, потом все пары, где второе случилось не позже span действий после первого.
function* cases(scene,side,span){
 const all=(ops,from=0,to=ops.length)=>{const out=[];for(let i=from;i<Math.min(to,ops.length);i++)for(const e of [...POINTS[ops[i]].map(x=>'crash:'+x),...FAULTS[ops[i]]])out.push([i,e]);return out};
 const base=run(scene,side);yield 1;
 for(const [i,e] of all(base.w.ops)){
  const one=run(scene,side,{[i]:e});yield 1;
  for(const [j,f] of all(one.w.ops,i+1,i+1+span)){run(scene,side,{[i]:e,[j]:f});yield 2}
 }
}
function random(seed){
 let s=seed%2147483646+1;const r=()=>(s=s*48271%2147483647)/2147483647,of=a=>a[Math.floor(r()*a.length)];
 const some=n=>Array.from({length:Math.floor(r()*n)},()=>+(r()).toFixed(2)),why=['system','system','unknown'];
 const steps=[enter('A')];for(let i=0,n=4+Math.floor(r()*14);i<n;i++)steps.push(of([tick,tick,tick,tick,['wait',of([500,3000,6000])],['move',of([940,960,1000,1050])],['more','entry',20],['cancel','stop',of(why)],['stas',of(['pause','resume','resume','close','close','manual'])],['enot','close'],enter(of(['A','B','C','D'])),['push',[0,2,1,0]],...(r()<.04?[['alien',of([1,-1]),30]]:[])]));
 const scene={name:'случай '+seed,set:{share:{entry:some(4),exit:some(4)},refuse:{stop:some(3).map(()=>'system'),entry:r()<.1?['system']:[]},after:{exit:some(3).map(()=>of(why))}},steps};
 if(r()<.1)scene.set.stuck=of([1,3,99]);
 const p=of([.01,.04,.1]);
 return run(scene,of([1,-1]),{},(type)=>r()<p?of([...POINTS[type].map(x=>'crash:'+x),...FAULTS[type]]):undefined);
}
module.exports={SCENES,run,cases,random};
const SPAN=+(isMainThread?process.argv[3]:workerData?.storm?.span)||4;
if(!isMainThread&&workerData?.storm){
 const {jobs,seeds}=workerData.storm,out={one:0,two:0,random:0,crashes:0,faults:0,errors:[]};
 for(const [i,side] of jobs)try{for(const n of cases(SCENES[i],side,SPAN))n===1?out.one++:out.two++}catch(e){out.errors.push(e.message)}
 for(const k of seeds)try{const {w}=random(k);out.random++;out.crashes+=w.crashes;out.faults+=w.faults}catch(e){if(out.errors.length<5)out.errors.push(e.message)}
 parentPort.postMessage(out);
}else if(require.main===module&&isMainThread){
 const count=+(process.argv[2]||100000),jobs=SCENES.flatMap((_,i)=>[[i,1],[i,-1]]),n=4,t=Date.now(),outs=[];
 Promise.all(Array.from({length:n},(_,k)=>new Promise((ok,no)=>new Worker(__filename,{workerData:{storm:{span:SPAN,jobs:jobs.filter((_,i)=>i%n===k),seeds:Array.from({length:Math.ceil(count/n)},(_,i)=>i*n+k+1)}}}).on('message',m=>outs.push(m)).once('error',no).once('exit',ok)))).then(()=>{
  const total=k=>outs.reduce((a,o)=>a+o[k],0),errors=outs.flatMap(o=>o.errors);
  const res={engine:crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,'guard.js'))).digest('hex').slice(0,12),scenes:SCENES.length,one:total('one'),two:total('two'),random:total('random'),crashes:total('crashes'),faults:total('faults'),broken:errors.length};
  console.log(res,((Date.now()-t)/1000).toFixed(0)+' с');for(const e of errors.slice(0,12))console.log('НАРУШЕНО',e);
  if(errors.length)process.exitCode=1;else fs.writeFileSync(path.join(__dirname,'guard.json'),JSON.stringify(res)+'\n');
 });
}
