'use strict';
// Только функции обработки журнала и показа. Без запуска службы, браузера и приложения.
const {test}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {observe,screen,unavailable,pageFor}=require('./service.cjs'),Keeper=require('./keeper.js'),Trade=require('./trade.js');
const {world,START,H}=require('./keeper.world.cjs');
const options=w=>({io:w.f,get:w.m.get,local:()=>w.m.now,mono:()=>w.m.now+.25,source:'учёба',plan:{symbol:'TESTUSDT',tf:'1h',risk:.01}});
const poll=async(w,k,dt=0)=>{w.m.now+=dt;const r=await k.look();A.ok(r.ok,r.why);return k.view()};
test('служба всегда проверяет наблюдение, журнал восстанавливается в том же режиме',async()=>{
 const w=world(1,{at:START+9*H-55000}),k=observe({...options(w),requireVerified:false});
 await poll(w,k);const v=await poll(w,k,60000);
 A.ok(v.requireVerified);A.equal(v.deal,null);A.equal(v.unverified,1);
 const first=w.log()[0];A.match(first.engine,/^[a-f0-9]{12}:verified-v2$/);
 w.f.text=Keeper.restore(w.f.text,w.m.now);
 const z=observe(options(w)).view();
 A.equal(z.mode,'pause');A.equal(z.requireVerified,true);A.equal(z.dead,'');
});
test('старый режим и иной движок только для просмотра. Пустое хранилище создаёт отдельную историю',async()=>{
 for(const verified of [false,true]){
  const w=world(1),old=Keeper.open({...options(w),requireVerified:verified,engine:'старый'});
  await poll(w,old);const text=w.f.text,k=observe(options(w));
  A.match(k.view().dead,/только для просмотра/);
  A.equal((await k.look()).ok,false);A.equal(k.stop(),false);
  const next=world(1),fresh=observe(options(next));
  const v=await poll(next,fresh);A.equal(v.dead,'');A.equal(v.requireVerified,true);
  A.equal(w.f.text,text);A.equal(old.view().dead,'');
 }
});
test('без подтверждённого календаря итог скрыт в данных экрана и закрыт для оценки, выход в журнале сохранён',async()=>{
 const w=world(1,{at:START+9*H-25000}),k=observe(options(w));
 await poll(w,k);await poll(w,k,30000);const v=await poll(w,k,8*H);
 A.match(unavailable(v),/Учебные/);
 const model={...v,source:'binance'},out=screen(model);
 A.match(unavailable(model),/Календарь/);
 A.equal(out.fundingVerified,false);A.deepEqual(out.summary,{trades:1});A.equal(out.meanR,null);
 const e=out.events.find(e=>e.type==='exit');
 A.equal(e.why,'stop');A.ok(!('netR' in e)&&!('net' in e)&&!('funding' in e));
 A.ok(Number.isFinite(v.events.find(e=>e.type==='exit').netR));A.equal(Keeper.read(w.f.text).broken,'');
});
const file=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
const piece=(src,start,stop)=>{
 const a=src.indexOf(start),b=src.indexOf(stop,a);A.ok(a>=0&&b>a,start);return src.slice(a,b);
};
const trader=file('trader.js').replace('/* ENGINE_ID */','0123abc456de');
test('служба не отдаёт прежнюю, недоступную или собранную с другим движком страницу',async()=>{
 const w=world(),k=observe(options(w));await poll(w,k);
 const engine=w.log()[0].engine.split(':')[0];
 const marker='<meta name="enot-service" content="verified-v2">';
 const code=file('trader.js').replace('/* ENGINE_ID */',engine);
 const current=marker+'<title>Енот</title><script>'+code+'</script>';
 A.deepEqual(pageFor(()=>current),{status:200,html:current});
 for(const stale of [code,marker,marker+trader,current.replace('verified-v2','verified-v1')]){
  const r=pageFor(()=>stale);
  A.equal(r.status,503);A.match(r.why,/сборка/);A.equal(r.html,undefined);
 }
 A.equal(pageFor(()=>{throw Error('нет файла')}).status,503);
});
const widget=()=>({children:[],dataset:{},append(...a){this.children.push(...a)},replaceChildren(...a){this.children=a}});
function render(){
 const nodes={},el=id=>nodes[id]??=widget(),doc={createElement:widget,getElementById:el};
 // Вырезаем только синхронные функции форматирования. Источник данных — параметры теста.
 const api=Function('document','Trade','money','stamp','clock','log','open',
  '"use strict";'+piece(trader,'const el=id','const {frames}')+
  'const checkedAt=1,bad="",sure=true;'+piece(trader,'const words=','async function step()')+
  piece(trader,'function holding()','function paint()')+'return {KEY,ENGINE,stats,rows,holding,shield};');
 const trial=price=>api(doc,Trade,String,String,String,{risk:.01,state:{equity:10,plan:{bar:H,d:1,stop:99}}},[H,price]);
 return {trial,el,doc};
}
test('браузер хранит реконструкцию отдельно, проверяет объём и не обещает защиту',()=>{
 const {trial,el}=render(),x=trial(100);
 A.notEqual(x.KEY,'enot-trial-v1');A.equal(x.ENGINE,'0123abc456de:shadow-v1');
 A.equal(trial(101.5).holding(),null);A.equal(x.holding().entry,100);x.shield(x.holding(),false,2);
 A.match(el('trGuard').textContent,/Защита неизвестна/);
 A.match(file('trader.html'),/УЧЕБНАЯ РЕКОНСТРУКЦИЯ/);
 A.match(file('trader.html'),/календарь списаний не проверены/);
 const old='enot-trial-v1',saved=[],store={length:2,key:i=>[x.KEY,old][i]};
 Function('localStorage','document','save','el','KEY',piece(trader,'// Прежние журналы','el(\'Stop\').onclick'))(store,{createElement:widget},k=>saved.push(k),el,x.KEY);
 A.equal(el('Archives').children.length,1);el('Archives').children[0].onclick();A.deepEqual(saved,[old]);
});
test('оба экрана показывают отказ и выход без неподтверждённых денег и R',()=>{
 const x=render().trial(100);
 const text=x.rows([{type:'skip',why:'unverified',t:1,intime:true},{type:'exit',why:'stop',price:99,d:1,t:2,net:444,netR:555}],2)
  .flatMap(tr=>tr.children.map(td=>td.textContent)).join(' ');
 A.match(text,/Вход пропущен/);A.match(text,/Неизвестен/);A.doesNotMatch(text,/444|555|USDT/);
 A.doesNotMatch(JSON.stringify(x.stats({trades:1,net:999},3,444)),/999|444/);
});
test('экран службы различает наблюдение и архив, показывает отказ и причину незачёта',async()=>{
 const {trial,el,doc}=render(),w=world(1,{at:START+9*H-55000}),k=observe(options(w));
 await poll(w,k);const v={...screen(await poll(w,k,60000)),copy:{},me:{role:'view'},devices:[]};
 const paint=Function('document','Market','EnotTrial','view','box',
  '"use strict";const {way,num,stats,rows}=EnotTrial,clock=String,stamp=String,money=String,$=id=>document.getElementById("kp"+id);let paired=0,pending=null;'+
  piece(file('service.js'),'const reasons=','// Один запрос')+'paint();');
 const show=x=>paint(doc,require('./market.js'),trial(100),x,{querySelectorAll:()=>[]});
 show(v);A.match(el('kpWhere').textContent,/по наблюдению/);
 A.match(el('kpCalendar').textContent,/итог неизвестен/);
 A.ok(el('kpFacts').children.some(x=>x.children[0].textContent.includes('без подтверждения')&&x.children[1].textContent==='1'));
 show({...v,requireVerified:false,dead:'только просмотр',stuck:true});
 A.match(el('kpWhere').textContent,/Архив/);A.match(el('kpLink').textContent,/новую папку/);
 A.match(file('service.html'),/id="kpCalendar"/);
});
