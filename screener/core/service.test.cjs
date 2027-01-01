'use strict';
// Служба настоящими процессами: обрыв, вторая программа, копии, права по сети, два экрана в Chromium. Рынок учебный, часы ускорены.
const {test:one,describe,before,after}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),http=require('node:http'),{spawn,spawnSync}=require('node:child_process');
const {stage}=require('./lesson.cjs'),Trade=require('./trade.js'),{parse}=require('./market.js'),Keeper=require('./keeper.js');
const M5=3e5,SPEED=20,STEP=.006,root=fs.mkdtempSync(path.join(os.tmpdir(),'enot-service-')),procs=new Set();
after(()=>{for(const p of procs)p.kill('SIGKILL');fs.rmSync(root,{recursive:true,force:true})});
const wait=ms=>new Promise(ok=>setTimeout(ok,ms)),free=()=>new Promise(ok=>{const s=http.createServer().listen(0,'127.0.0.1',()=>{const {port}=s.address();s.close(()=>ok(port))})});
async function until(fn,what='',ms=25000){for(const end=Date.now()+ms;Date.now()<end;await wait(60)){const x=await fn();if(x)return x}throw Error('Не дождались: '+what)}
// Миг перед закрытием свечи, после которой будет вход, а сделка проживёт от min до max свечей.
function scene(min,max){
 for(let seed=1;seed<400;seed++){
  const base=Date.UTC(2026,1,2,3),m=stage(seed,base,STEP);m.now=base+40*M5;
  const s=Trade.create(1000,base-M5),rows=parse(m.rows('5m',base-250*M5,1000),'5m',m.now).closed,e=Trade.advance(s,rows,'5m');
  const i=e.findIndex(x=>x.type==='enter'),out=e[i+1];
  if(i>=0&&e[i].t-base<=3*M5&&out?.type==='exit'){const n=(out.t-e[i].t)/M5;if(n>=min&&n<=max)return {seed,base:e[i].t-60000,enter:e[i],exit:out}}
 }
 throw Error('Нет подходящей сцены.');
}
function run(file,args,ready,env={}){
 const p=spawn(process.execPath,[path.join(__dirname,file),...args.map(String)],{env:{...process.env,...env}});procs.add(p);p.log='';
 p.stdout.on('data',d=>p.log+=d);p.stderr.on('data',d=>p.log+=d);p.gone=new Promise(ok=>p.on('close',code=>{procs.delete(p);ok(code)}));
 p.up=until(()=>ready.test(p.log)||p.exitCode!==null&&(()=>{throw Error(file+': '+p.log)})(),file).then(()=>p);return p;
}
let count=0;
async function world(sc,{speed=SPEED,env}={}){
 const w={dir:path.join(root,'w'+ ++count),market:await free(),port:await free(),clock:[Date.now()+1500,sc.base,speed].join()};
 await run('lesson.cjs',[w.market,sc.seed,w.clock,STEP],/готов/).up;
 w.args=[w.dir,'--port',w.port,'--source','http://127.0.0.1:'+w.market+'/','--clock',w.clock];
 w.start=async(more=['--pair','BTC','--tf','5m'])=>{w.p=run('service.cjs',[...w.args,...more],/Енот работает/,env);await w.p.up;w.code=/#code=(\w+)/.exec(w.p.log)?.[1]||'';return w.p};
 w.fail=x=>fetch('http://127.0.0.1:'+w.market+'/fail/'+x);
 w.ask=(at,body={},{token=w.token,headers={}}={})=>new Promise((ok,no)=>{
  const q=http.request({agent:false,host:'127.0.0.1',port:w.port,path:'/api/'+at,method:'POST',headers:{'content-type':'application/json',origin:'http://127.0.0.1:'+w.port,host:'127.0.0.1:'+w.port,...(token?{authorization:'Bearer '+token}:{}),...headers}},r=>{let b='';r.on('data',d=>b+=d);r.on('end',()=>{try{ok({status:r.statusCode,x:JSON.parse(b)})}catch(e){no(e)}})});
  q.on('error',no);q.end(typeof body==='string'?body:JSON.stringify(body));
 });
 w.state=async()=>(await w.ask('state')).x;w.now=()=>Math.round(sc.base+(Date.now()-+w.clock.split(',')[0])*speed);
 w.pair=async(code=w.code)=>{const {x}=await w.ask('pair',{code,name:'проба'},{token:''});return x.token};
 w.journal=()=>fs.readFileSync(path.join(w.dir,'journal.log'),'utf8');
 await w.start();w.token=await w.pair();return w;
}
const command=(v,action,more={})=>({id:'проба'.length+'-'+Math.random().toString(36).slice(2,12)+'-xx',account:v.account,action,at:v.now,...(action==='close'?{deal:v.deal,version:v.version}:action==='resume'?{version:v.modeVersion}:{}),...more});
describe('служба',{concurrency:3},()=>{
const test=(name,fn)=>one(name,{timeout:90000},fn);
test('kill -9 во время сделки: замок снят, вторая программа не пишет, выход один и по тому же стопу',async()=>{
 const sc=scene(2,3),w=await world(sc,{speed:30});await until(async()=>(await w.state()).holding,'сделка');
 // Вторая программа на той же папке.
 const other=run('service.cjs',[w.dir,'--port',await free(),'--source','http://127.0.0.1:'+w.market+'/','--clock',w.clock],/./);A.equal(await other.gone,1);A.match(other.log,/уже ведёт другая/);
 const busy=run('service.cjs',[path.join(root,'другая'),'--port',w.port,'--source','http://127.0.0.1:'+w.market+'/','--clock',w.clock],/./);A.equal(await busy.gone,1);A.match(busy.log,/занят/);
 w.p.kill('SIGKILL');await w.p.gone;await wait(3000);await w.start([]);A.equal(w.code,'');
 let v=await w.state();A.equal(v.deal,sc.enter.t);A.equal(v.crashes,1);A.equal(v.steady,false);A.ok(v.gaps[0].trade);
 v=await until(async()=>{const x=await w.state();return x.events.some(e=>e.type==='exit')&&x},'выход',60000);
 const outs=v.events.filter(e=>e.type==='exit'),plain=e=>[e.t,e.why,e.price,e.opened,e.entry];A.deepEqual(plain(outs[0]),plain(sc.exit));A.equal(outs.filter(e=>e.opened===sc.enter.t).length,1);
 w.p.kill('SIGTERM');A.equal(await w.p.gone,0);A.ok(!fs.existsSync(path.join(w.dir,'lock.json')));A.equal(Keeper.read(w.journal()).s.clean,true);
});
test('права по сети: адрес, страница, ключ, код; команда и отзыв переживают kill -9',async()=>{
 const sc=scene(6,30),w=await world(sc);const v0=await w.state();
 for(const [headers,token,status] of [[{host:'evil.test'},w.token,403],[{origin:'http://evil.test'},w.token,403],[{origin:'null'},w.token,403],[{'content-type':'text/plain'},w.token,403],[{},'',401],[{},'0'.repeat(64),401]])A.equal((await w.ask('state',{},{headers,token})).status,status);
 // Страница тоже не отдаётся чужому имени: иначе её адрес можно подменить.
 A.equal(await new Promise((ok,no)=>http.get({agent:false,host:'127.0.0.1',port:w.port,path:'/Enot.html',headers:{host:'evil.test:'+w.port}},r=>{r.resume();ok(r.statusCode)}).on('error',no)),403);
 A.equal((await w.ask('state','{')).status,400);A.equal((await w.ask('state','null')).status,400);A.equal((await fetch('http://127.0.0.1:'+w.port+'/api/state')).status,404);A.equal((await fetch('http://127.0.0.1:'+w.port+'/../service.cjs')).status,404);
 await w.ask('state','x'.repeat(9000)).then(r=>A.equal(r.status,413),()=>{});
 A.equal((await w.ask('pair',{code:w.code},{token:''})).status,403);
 // Странное имя устройства не роняет программу.
 const odd=(await w.ask('code',{role:'view'})).x.code;A.equal((await w.ask('pair',{code:odd,name:{toString:null}},{token:''})).status,200);for(const k of [5,'x',[],{n:{}}])A.equal((await w.ask('state',{known:k})).status,200);
 // Пять ошибок сжигают код.
 let {code}=(await w.ask('code',{role:'owner'})).x;for(let i=0;i<5;i++)A.equal((await w.ask('pair',{code:'x'+i},{token:''})).status,403);A.equal((await w.ask('pair',{code},{token:''})).status,403);
 const eye=await w.pair((await w.ask('code',{role:'view'})).x.code),two=await w.pair((await w.ask('code',{role:'owner'})).x.code);A.ok(eye&&two);
 A.equal((await w.ask('code',{role:'owner'},{token:eye})).status,403);A.equal((await w.ask('revoke',{id:v0.me.id},{token:eye})).status,403);A.equal((await w.ask('command',command(v0,'pause'),{token:eye})).status,409);
 A.deepEqual((await w.ask('state',{},{token:eye})).x.devices,[]);
 await until(async()=>(await w.state()).holding,'сделка');const v=await w.state(),c=command(v,'close'),old=(await w.ask('deals')).x.events.length;
 const [a,b]=await Promise.all([w.ask('command',c),w.ask('command',command(v,'close'),{token:two})]);A.ok(a.x.ok&&b.x.ok,JSON.stringify([a,b]));
 await until(async()=>(await w.state()).deal!==v.deal,'закрытие');
 {const x=(await w.ask('deals',{},{token:eye})).x;A.ok(x.events.length>old);A.ok(x.events.some(e=>e.opened===v.deal));A.deepEqual(Object.keys(x.events[0]),['type','opened','t','netR'])}
 A.equal((await w.ask('command',c,{token:two})).status,409);
 const me=(await w.ask('state',{},{token:two})).x.me.id;fs.mkdirSync(path.join(w.dir,'devices.json.tmp'));A.ok((await w.ask('revoke',{id:me})).x.ok);A.equal((await w.ask('state',{},{token:two})).status,401);
 w.p.kill('SIGKILL');await w.p.gone;await w.start([]);
 A.deepEqual((await w.ask('command',c)).x,{ok:a.x.ok,why:a.x.why,repeat:true});A.equal((await w.ask('state',{},{token:two})).status,401);A.equal((await w.ask('state',{},{token:eye})).status,200);
 A.equal((await w.state()).events.filter(e=>e.type==='exit'&&e.opened===v.deal).length,1);
 // Срок ключа вышел: подменяем дату в файле устройств.
 fs.rmdirSync(path.join(w.dir,'devices.json.tmp'));const file=path.join(w.dir,'devices.json'),kept=fs.readFileSync(file,'utf8'),list=JSON.parse(kept);
 w.p.kill('SIGKILL');await w.p.gone;fs.writeFileSync(file,JSON.stringify(list.map(d=>d.role==='view'?{...d,until:Date.now()-1}:d)));await w.start([]);A.equal((await w.ask('state',{},{token:eye})).status,401);A.equal((await w.ask('state')).status,200);
 const all=w.journal()+fs.readFileSync(path.join(w.dir,'devices.json'),'utf8')+fs.readdirSync(path.join(w.dir,'copies')).map(f=>fs.readFileSync(path.join(w.dir,'copies',f),'utf8')).join('');
 for(const t of [w.token,eye,two,code])A.ok(!all.includes(t));A.ok(!w.journal().includes(JSON.parse(fs.readFileSync(path.join(w.dir,'devices.json')))[0].key));
});
test('копии: читаются обратно, семь последних, восстановление только в новую папку, ошибка видна',async()=>{
 const sc=scene(4,30),w=await world(sc);await until(async()=>{const v=await w.state();return v.holding&&v.n>12},'сделка');w.p.kill('SIGTERM');await w.p.gone;
 const {copies}=require('./service.cjs'),dir=path.join(w.dir,'copies'),text=w.journal(),names=()=>fs.readdirSync(dir).filter(f=>/^journal/.test(f));
 fs.writeFileSync(path.join(dir,'чужое.txt'),'1');const c=copies(dir),lines=text.split('\n');
 for(let i=0;i<9;i++)A.ok(c.make(lines.slice(0,-1-i).join('\n')+'\n'));A.ok(c.make(text));A.equal(names().length,7);A.ok(fs.existsSync(path.join(dir,'чужое.txt')));
 const old=c.state().at;A.equal(c.make(text.replace('"bars":1','"bars":4')),null);A.match(c.state().error,/повреждён/);A.equal(c.state().at,old);
 {const f=names().sort((a,b)=>a.match(/\d+/)-b.match(/\d+/)).at(-1),good=fs.readFileSync(path.join(dir,f));fs.writeFileSync(path.join(dir,f),'порча\n');const b=copies(dir).state();A.match(b.error,/не читается/);A.ok(b.at);fs.writeFileSync(path.join(dir,f),good)}
 const from=path.join(dir,'journal-'+(lines.length-1)+'.log'),to=path.join(root,'новая'),cli=(...a)=>spawnSync(process.execPath,[path.join(__dirname,'service.cjs'),'restore',...a],{encoding:'utf8'});
 A.equal(cli(from,w.dir).status,1);A.equal(w.journal(),text);const r=cli(from,to);A.equal(r.status,0,r.stderr);A.match(r.stdout,/паузе/);A.deepEqual(fs.readdirSync(to),['journal.log']);
 // Папка копий недоступна: служба работает, ошибка видна.
 fs.writeFileSync(path.join(to,'copies'),'');w.args[0]=to;const token=w.token;await w.start([]);A.ok(w.code);A.equal((await w.ask('state')).status,401);
 w.token=await w.pair();const v=await w.state();A.equal(v.mode,'pause');A.equal(v.deal,sc.enter.t);A.ok(v.copy.error);A.equal(v.copy.at,null);await until(async()=>(await w.state()).alive,'свежая цена');A.notEqual(token,w.token);A.ok(v.restored);
});
test('четыре запуска сразу на старом замке: остаётся одна программа',async()=>{
 const w=await world(scene(4,30));w.p.kill('SIGKILL');await w.p.gone;
 const all=await Promise.all([1,2,3,4].map(async()=>run('service.cjs',[w.dir,'--port',await free(),...w.args.slice(3)],/Енот работает|уже ведёт/)));await Promise.all(all.map(p=>p.up.catch(()=>{})));await wait(1500);
 A.equal(all.filter(p=>p.exitCode===null).length,1);A.equal(all.filter(p=>/уже ведёт/.test(p.log)).length,3);
});
test('замок перехвачен сразу после записи: первая программа уступает и чужой замок не трогает',async()=>{
 const {serve}=require('./service.cjs'),dir=path.join(root,'замок'),lock=path.join(dir,'lock.json');fs.mkdirSync(dir);
 const timer=setInterval(()=>{if(fs.existsSync(lock)&&fs.readFileSync(lock,'utf8')){clearInterval(timer);fs.writeFileSync(lock,JSON.stringify({port:1,id:'чужая'}))}},5);
 let s=null;try{await A.rejects(async()=>{s=await serve({dir,port:0,source:'http://127.0.0.1:9/',say:()=>{}})},/уже ведёт другая/)}finally{clearInterval(timer);await s?.stop()}
 A.equal(JSON.parse(fs.readFileSync(lock,'utf8')).id,'чужая');A.ok(!fs.existsSync(path.join(dir,'journal.log')));
});
test('кроме источника служба никуда не обращается',async()=>{
 const file=path.join(root,'сеть.log'),hook=path.join(root,'hook.cjs');
 fs.writeFileSync(hook,"const net=require('net'),fs=require('fs'),c=net.Socket.prototype.connect;net.Socket.prototype.connect=function(...a){const o=Array.isArray(a[0])?a[0][0]:a[0];fs.appendFileSync(process.env.ENOT_NET,(o.host||o.path)+':'+o.port+'\\n');return c.apply(this,a)}");
 const w=await world(scene(4,30),{env:{NODE_OPTIONS:'--require '+hook,ENOT_NET:file}});await until(async()=>(await w.state()).holding,'сделка');
 A.deepEqual([...new Set(fs.readFileSync(file,'utf8').trim().split('\n'))],['127.0.0.1:'+w.market]);
});
test('два экрана: код из ссылки, закрытие со второго, обрыв источника и программы видны',async()=>{
 const {chromium}=require('playwright'),browser=await chromium.launch(),errors=[];
 try{
  const sc=scene(6,30),w=await world(sc);
  const screen=async(code,size)=>{const ctx=await browser.newContext({viewport:size,deviceScaleFactor:process.env.ENOT_SHOT?2:1}),p=await ctx.newPage();p.on('pageerror',e=>errors.push(String(e)));await p.route(/^https:/,r=>r.abort());await p.routeWebSocket(/.*/,s=>s.close());await p.goto('http://127.0.0.1:'+w.port+'/Enot.html'+(code?'#code='+code:''));await p.click('#screens [data-screen=paper]');return p};
  const says=(p,id,re)=>p.waitForFunction(([id,re])=>new RegExp(re).test(document.getElementById('kp'+id).textContent),[id,re.source],{timeout:20000}).catch(async e=>{throw Error(id+' '+re+' · '+await p.textContent('#keep'))});
  const {code}=(await w.ask('code',{role:'owner'})).x,pc=await screen(code,{width:1240,height:900});await says(pc,'Where',/BTC · 5 м.*учебный/);A.ok(!pc.url().includes(code));A.ok(await pc.locator('#trial').isHidden());A.ok(await pc.locator('#kpPair').isHidden());A.ok(await pc.locator('#kpBody').isVisible());
  const phone=await screen('',{width:390,height:844});await phone.waitForSelector('#kpPair:not([hidden])');A.ok(await phone.locator('#kpBody').isHidden());await phone.fill('#kpCode','неверный');await phone.click('#kpPair button');await says(phone,'Link',/Кода нет/);
  await pc.click('#kpUsers summary');await pc.click('#kpOwner');await says(pc,'New',/\w{10}/);await phone.fill('#kpCode',(await pc.textContent('#kpNew')).slice(0,10));await phone.click('#kpPair button');
  await says(phone,'Guard',/Защита стоит/);A.ok(await phone.locator('#kpPair').isHidden());await says(pc,'New',/^$/);await says(pc,'Guard',/Защита стоит/);A.ok(await phone.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  // Источник пропал: защита неизвестна, потом виден пропуск.
  await w.fail('offline');await says(pc,'Guard',/неизвестна.*Нет связи/);await wait(1000);await w.fail('');await says(pc,'Guard',/стоит|Стоп задет|нечего/);await says(pc,'Facts',/пропусков/);await says(pc,'Gaps',/связи с источником/);
  if(process.env.ENOT_SHOT){await pc.click('#kpHoles summary');await pc.click('#keep summary:has-text("Журнал")');await pc.waitForTimeout(300);await pc.screenshot({path:process.env.ENOT_SHOT+'-pc.png'});await phone.screenshot({path:process.env.ENOT_SHOT+'-phone.png'})}
  const v=await w.state();
  if(v.deal===sc.enter.t){
   // Ответ на команду потерян: тот же номер уходит ещё раз.
   let n=0;const ids=[];await phone.route('**/api/command',async r=>{ids.push(r.request().postDataJSON().id);if(!n++){await r.fetch();return r.abort()}return r.continue()});
   await phone.click('[data-act=close]');await says(phone,'Answer',/Закрываю|Уже/);A.ok(ids.length>=2&&new Set(ids).size===1);
   await until(async()=>(await w.state()).deal!==sc.enter.t,'закрытие');await says(pc,'Rows',/Закрыл Стас|Стоп|Цель/);A.equal((await w.state()).events.filter(e=>e.type==='exit'&&e.opened===sc.enter.t).length,1);
  }
  await phone.click('[data-act=pause]');await says(pc,'Now',/паузе/);await pc.click('[data-act=resume]');await says(pc,'Answer',/разрешены|Отказ/);
  // Вкладка «Проверка» видит сделки службы. Учебные не сравнивает, рыночные считает.
  {const say=(id,re)=>pc.waitForFunction(([id,re])=>new RegExp(re).test(document.getElementById(id).textContent),[id,re.source],{timeout:20000}).catch(async()=>{throw Error(id+' '+await pc.textContent('#'+id))});
   const all=Keeper.read(w.journal()).s.events.filter(e=>e.type==='exit').length,d=(await w.ask('deals')).x;A.ok(d.events.length>=all);A.equal((await w.ask('deals',{},{token:''})).status,401);
   await pc.click('#screens [data-screen=proof]');await say('drLive',/^Енот без экрана, учебный поток, не рынок: закрыто \d+.*не проверялась/);A.match(await pc.textContent('#meCase'),/Пример/);
   await pc.route('**/api/deals',r=>r.fulfill({json:{...d,source:'binance',symbol:'BTCUSDT',tf:'1h',since:d.since-9e8,state:{pos:{t:Math.floor(d.since/36e5)*36e5,d:1,stop:1}},events:[1,2,3].map(n=>({type:'exit',opened:d.since-n*1e7,t:d.since-n*1e7+1e6,netR:-1}))}}));
   await pc.click('#screens [data-screen=proof]');await say('drLive',/^Енот без экрана: закрыто 3, открыто 1\..*не доказана/);await say('meCase',/Открытая сделка/);
   await pc.unroute('**/api/deals');await pc.click('#screens [data-screen=paper]')}
  w.p.kill('SIGKILL');await w.p.gone;await says(pc,'Now',/не отвечает/);await says(pc,'Guard',/неизвестна/);A.ok(await pc.locator('[data-act=close]').isDisabled());
  await w.start([]);await says(pc,'Facts',/Обрывов 1/);
  // Подняли раннюю копию: экран, видевший больше, говорит об этом и после нового подключения.
  await says(pc,'Rows',/./);const text=w.journal(),to=path.join(root,'ранняя');w.p.kill('SIGTERM');await w.p.gone;fs.writeFileSync(path.join(root,'ранняя.log'),text.split('\n').slice(0,6).join('\n')+'\n');
  require('./service.cjs').restore(path.join(root,'ранняя.log'),to);w.args[0]=to;await w.start([]);await pc.waitForSelector('#kpPair:not([hidden])');A.equal(await pc.textContent('#kpAnswer'),'');await pc.fill('#kpCode',w.code);await pc.click('#kpPair button');
  await says(pc,'Link',/более новую историю.*Поднято из копии/);A.ok(await pc.locator('[data-act=resume]').isVisible());await pc.click('#kpSeen');await pc.waitForFunction(()=>!/более новую/.test(document.getElementById('kpLink').textContent));A.ok(await pc.locator('#kpSeen').isHidden());
  A.deepEqual(errors,[]);
 }finally{await browser.close()}
});
});
