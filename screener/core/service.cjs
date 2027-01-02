'use strict';
// Енот без экрана. Правила в SERVICE.md. Адрес только 127.0.0.1, заявок и ключей биржи нет.
// node service.cjs НОВАЯ_ПАПКА --pair BTCUSDT --tf 1h --risk 1     новое наблюдение
// то же с --no-refill                                       без автопополнения счёта
// node service.cjs ПАПКА                                     продолжить прежнее
// node service.cjs ПАПКА --code                              ещё и новый код, если все устройства потеряны
// node service.cjs restore КОПИЯ НОВАЯ_ПАПКА                 поднять журнал из копии
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),crypto=require('node:crypto'),Keeper=require('./keeper.js'),Market=require('./market.js');
const POLL=15000,DAY=864e5,KEEP=7,CODE=600000,LIFE=30*DAY,GONE=90000,BINANCE='https://fapi.binance.com/fapi/v1/';
const hash=t=>crypto.createHash('sha256').update(t).digest('hex');
// Файл появляется целиком или не появляется.
function whole(file,data){
 const tmp=file+'.tmp',fd=fs.openSync(tmp,'w',0o600);
 try{fs.writeFileSync(fd,data);fs.fsyncSync(fd)}finally{fs.closeSync(fd)}
 fs.renameSync(tmp,file);
}
const disk=file=>({
 read:()=>{try{return fs.readFileSync(file,'utf8')}catch(e){if(e.code==='ENOENT')return '';throw e}},
 size:()=>{try{return fs.statSync(file).size}catch(e){if(e.code==='ENOENT')return 0;throw e}},
 cut:n=>{const fd=fs.openSync(file,'r+');try{fs.ftruncateSync(fd,n);fs.fsyncSync(fd)}finally{fs.closeSync(fd)}},
 append:t=>{const fd=fs.openSync(file,'a',0o600);try{const b=Buffer.from(t);let at=0;while(at<b.length)at+=fs.writeSync(fd,b,at);fs.fsyncSync(fd)}finally{fs.closeSync(fd)}}
});
// Общая пауза при лимите: Binance просит не повторять раньше срока.
function client(base,mono){
 let until=0;
 return async(route,signal)=>{
  if(mono()<until)throw Error('Источник просил подождать.');
  const r=await fetch(base+route,{signal:AbortSignal.any([signal,AbortSignal.timeout(7000)]),redirect:'error'});
  if([418,429].includes(r.status)){until=mono()+Math.max(60,Number(r.headers.get('retry-after'))||0)*1000;throw Error('Источник ограничил запросы.')}
  if(!r.ok)throw Error([401,403,451].includes(r.status)?'Источник запретил доступ.':'Источник ответил ошибкой '+r.status+'.');
  return r.json();
 };
}
// Копия засчитана только после чтения обратно.
function copies(dir){
 const own=()=>fs.existsSync(dir)?fs.readdirSync(dir).filter(f=>/^journal-\d+\.log$/.test(f)).sort((a,b)=>a.match(/\d+/)-b.match(/\d+/)):[];
 let at=null,error='';
 // Недоступная папка копий не должна мешать вести сделку.
 try{for(const f of own().reverse()){const file=path.join(dir,f);if(!Keeper.read(fs.readFileSync(file,'utf8')).broken){at=fs.statSync(file).mtimeMs;break}error='Последняя копия не читается.'}}catch(e){error=e.message}
 return {state:()=>({at,error}),make(text){
  try{
   const j=Keeper.read(text);if(j.broken||!j.s.open)throw Error(j.broken||'Журнал пустой.');
   fs.mkdirSync(dir,{recursive:true});
   const file=path.join(dir,'journal-'+j.s.n+'.log'),good=Buffer.from(text).subarray(0,j.good);
   whole(file,good);
   if(!fs.readFileSync(file).equals(good))throw Error('Копия прочиталась иначе.');
   at=Date.now();error='';
   for(const f of own().slice(0,-KEEP))fs.unlinkSync(path.join(dir,f));
   return file;
  }catch(e){error=e.message;return null}
 }};
}
// Ключи устройств лежат отдельно от журнала и в копии не попадают. Хранится только отпечаток ключа.
function devices(file,keeper,now){
 let list=[],code=null;
 try{const x=JSON.parse(fs.readFileSync(file,'utf8'));if(Array.isArray(x))list=x}catch{}
 const valid=d=>now()<d.until&&!keeper.revoked(d.id);
 return {list:()=>list.filter(valid).map(({id,name,role,until})=>({id,name,role,until})),
  code(role){code={text:crypto.randomBytes(5).toString('hex'),role,until:now()+CODE,tries:5};return code.text},
  pair(text,name){
   if(!code||now()>code.until)return {ok:false,why:'Кода нет или он устарел.'};
   if(typeof text!=='string'||hash(text.trim().toLowerCase())!==hash(code.text)){if(!--code.tries)code=null;return {ok:false,why:'Неверный код.'}}
   const token=crypto.randomBytes(32).toString('hex'),d={id:crypto.randomBytes(4).toString('hex'),name:(typeof name==='string'&&name||'Экран').slice(0,40),role:code.role,until:now()+LIFE,key:hash(token)};
   const more=[...list,d];
   try{whole(file,JSON.stringify(more))}catch{return {ok:false,why:'Устройство не сохранилось.'}}
   list=more;code=null;keeper.pair(d.id,d.name,d.role);return {ok:true,token,id:d.id,role:d.role};
  },
  who(token){const k=typeof token==='string'&&token?hash(token):'';return list.find(d=>d.key===k&&valid(d))||null},
  revoke(id){
   const d=list.find(d=>d.id===id);if(!d)return {ok:false,why:'Такого устройства нет.'};
   // Достаточно любой из двух записей: журнала или файла устройств.
   const noted=keeper.revoke(id);list=list.filter(x=>x!==d);let saved=true;
   try{whole(file,JSON.stringify(list))}catch{saved=false}
   return noted||saved?{ok:true,why:''}:{ok:false,why:'Отозвано до перезапуска: диск не пишет.'};
  }};
}
// Как в build.cjs. В самой записи Keeper дополнительно различает режимы допуска.
const engineId=()=>hash(['trade.js','market.js','account.js'].map(f=>fs.readFileSync(path.join(__dirname,f),'utf8')).join('')).slice(0,12);
const observe=options=>Keeper.open({...options,engine:engineId(),requireVerified:true});
// Старый экран не различает отказ unverified и неподтверждённые расходы.
function pageFor(read,engine=engineId()){
 let html;
 try{html=read()}catch{return {status:503,why:'Не удалось прочитать Enot.html. Проверь сборку экрана.'}}
 if(!html.includes('<meta name="enot-service" content="verified-v2">')||!html.includes("ENGINE='"+engine+":shadow-v1'")){
  return {status:503,why:'Экран и служба разных версий. Нужна новая сборка Enot.html.'};
 }
 return {status:200,html};
}
const different='Для нового наблюдения укажи новую папку. Прежний журнал оставь для просмотра.';
function unavailable(v){
 if(!v.open||v.dead)return v.dead||'Наблюдение ещё не началось.';
 if(!v.requireVerified||v.source!=='binance')return 'Учебные данные не участвуют в оценке.';
 if(v.fundingVerified!==true)return 'Календарь списаний не подтверждён. Финансовый результат неизвестен.';
 return '';
}
// Сам журнал нужен для продолжения расчёта и проверки. Непроверенные итоги за его пределы не передаём.
function screen(v){
 if(!v.open||!unavailable(v))return v;
 const events=v.events.map(e=>{
  if(e.type==='exit')return {type:e.type,t:e.t,seen:e.seen,intime:e.intime,opened:e.opened,d:e.d,why:e.why,price:e.price};
  if(e.type==='refill')return {type:e.type,t:e.t,seen:e.seen,intime:e.intime};
  return e;
 });
 return {...v,summary:{trades:v.summary.trades},meanR:null,events};
}
async function serve({dir,port=8757,plan,source=BINANCE,local=Date.now,speed=1,mono=()=>performance.now()*speed,poll=POLL,say=console.log,code:ask=false}){
 fs.mkdirSync(dir,{recursive:true});
 const journal=path.join(dir,'journal.log'),lock=path.join(dir,'lock.json'),me=crypto.randomBytes(8).toString('hex'),real=ms=>Math.max(1,ms/speed);
 // Сначала занимаем порт и папку, потом открываем журнал.
 let handle=(q,r)=>{r.writeHead(503).end()};
 const server=http.createServer((q,r)=>{if(q.url==='/api/alive'&&good(q)){r.writeHead(200,{'content-type':'application/json'}).end(JSON.stringify({enot:me}));return}handle(q,r)});
 server.headersTimeout=10000;server.requestTimeout=10000;
 await new Promise((ok,no)=>{server.once('error',e=>no(e.code==='EADDRINUSE'?Error('Порт '+port+' занят. Возможно, Енот уже работает.'):e));server.listen(port,'127.0.0.1',ok)});
 port=server.address().port;
 // Чужая страница не должна обращаться к нам под своим именем.
 function good(q){return [`127.0.0.1:${port}`,`localhost:${port}`].includes(q.headers.host)}
 try{
  for(let n=0;;n++){
   try{const fd=fs.openSync(lock,'wx',0o600);try{fs.writeFileSync(fd,JSON.stringify({port,id:me}))}finally{fs.closeSync(fd)}break}
   catch(e){
    if(e.code!=='EEXIST'||n>2)throw e;
    let old={},busy=false;try{old=JSON.parse(fs.readFileSync(lock,'utf8'))}catch{}
    if(old.port)try{busy=(await(await fetch('http://127.0.0.1:'+old.port+'/api/alive',{signal:AbortSignal.timeout(3000)})).json()).enot===old.id}catch{}
    if(busy)throw Error('Эту папку уже ведёт другая программа.');
    // Пока спрашивали прежнюю программу, замок мог занять кто-то третий.
    let same=false;try{same=JSON.stringify(JSON.parse(fs.readFileSync(lock,'utf8')))===JSON.stringify(old)}catch(x){same=x.code!=='ENOENT'}
    if(same)fs.rmSync(lock,{force:true});
   }
  }
  // Два запуска в один миг: остаётся тот, чей замок последний.
  await new Promise(ok=>setTimeout(ok,300));
  let own='';try{own=JSON.parse(fs.readFileSync(lock,'utf8')).id}catch{}
  if(own!==me)throw Error('Эту папку уже ведёт другая программа.');
 }catch(e){server.close();throw e}
 const io=disk(journal),keeper=observe({io,get:client(source,mono),local,mono,source:source===BINANCE?'binance':source,plan});
 const stock=copies(path.join(dir,'copies')),users=devices(path.join(dir,'devices.json'),keeper,Date.now);
 let timer=0,copied=-Infinity,closing=false,running=null;const eyes=new Map();
 function watchers(){for(const [id,t] of eyes)if(performance.now()-t>real(GONE)||keeper.revoked(id))eyes.delete(id);return eyes.size}
 async function tick(){
  clearTimeout(timer);if(closing)return;
  let r;
  try{r=await (running=keeper.look(AbortSignal.timeout(30000)))}catch(e){r={ok:false};say('Ошибка опроса: '+e.message)}
  if(closing)return;
  keeper.screens(watchers());
  const v=keeper.view();
  // Копия раз в сутки. Неудачную повторяем через час.
  if(keeper.ready()&&performance.now()-copied>real(stock.state().error?36e5:DAY)){copied=performance.now();stock.make(io.read())}
  const left=r.ok?keeper.next():null;
  clearTimeout(timer);timer=setTimeout(tick,real(v.dead?60000:left>0?Math.min(poll,left+1500):poll));
 }
 // Все закрытые сделки журнала для «Пропала ли польза» и «Помогает ли память». Экран состояния получает только последние записи.
 let told={n:-1};
 function deals(){
  const v=keeper.view();if(!v.open||v.dead)return null;
  if(told.n!==v.n){const {s,broken}=Keeper.read(io.read());if(broken)return null;told={n:v.n,x:{symbol:v.symbol,tf:v.tf,engine:s.open.engine,source:v.source,since:v.since,requireVerified:v.requireVerified,fundingVerified:v.fundingVerified,state:{pos:s.trade.pos},events:s.events.filter(e=>e.type==='exit').map(({type,opened,t,netR})=>({type,opened,t,netR}))}}}
  return told.x;
 }
 const page=()=>fs.readFileSync(path.join(__dirname,'Enot.html'),'utf8'),pageEngine=engineId();
 handle=(q,r)=>{
  const send=(status,x)=>{const b=JSON.stringify(x);r.writeHead(status,{'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'}).end(b)};
  if(!good(q))return send(403,{why:'Чужой адрес.'});
  const at=q.url.split('?')[0];
  if(q.method==='GET'&&(at==='/'||at==='/Enot.html')){
   const result=pageFor(page,pageEngine);
   if(result.status!==200)return send(result.status,{why:result.why});
   return r.writeHead(200,{'content-type':'text/html; charset=utf-8','cache-control':'no-store','x-frame-options':'DENY','referrer-policy':'no-referrer'}).end(result.html);
  }
  if(q.method!=='POST'||!at.startsWith('/api/'))return send(404,{why:'Нет такого адреса.'});
  if(q.headers.origin!=='http://'+q.headers.host||!/^application\/json/.test(q.headers['content-type']||''))return send(403,{why:'Чужая страница.'});
  let raw='';q.setEncoding('utf8');
  q.on('data',d=>{raw+=d;if(raw.length>4096){send(413,{why:'Слишком длинно.'});q.destroy()}});
  // Ошибка в одном запросе не должна останавливать сделку.
  q.on('end',()=>{try{answer()}catch(e){say('Ошибка запроса: '+e.message);if(!r.headersSent)send(500,{why:'Ошибка программы.'})}});
  function answer(){
   if(r.writableEnded)return;
   let x;try{x=JSON.parse(raw)}catch{return send(400,{why:'Неверный запрос.'})}
   if(!x||typeof x!=='object')return send(400,{why:'Неверный запрос.'});
   if(at==='/api/pair'){const a=users.pair(x.code,x.name);return send(a.ok?200:403,a)}
   const who=users.who((q.headers.authorization||'').replace(/^Bearer /,''));
   if(!who)return send(401,{why:'Устройство не подключено.'});
   if(at==='/api/state'){
    eyes.set(who.id,performance.now());
   return send(200,{...screen(keeper.view(x.known)),me:{id:who.id,name:who.name,role:who.role},devices:who.role==='owner'?users.list():[],copy:stock.state()});
   }
   if(at==='/api/deals'){
    const why=unavailable(keeper.view());if(why)return send(409,{why});
    const x=deals();return send(x?200:409,x||{why:'Журнал не читается.'});
   }
   if(at==='/api/leave'){eyes.delete(who.id);return send(200,{ok:true})}
   if(at==='/api/command'){const a=keeper.command(who,x);if(a.ok&&!a.repeat)Promise.resolve(running).catch(()=>{}).then(tick);return send(a.ok?200:a.unsure?503:409,a)}
   if(who.role!=='owner')return send(403,{why:'Нет права.'});
   if(at==='/api/code')return send(200,{code:users.code(x.role==='view'?'view':'owner')});
   if(at==='/api/revoke'){const a=users.revoke(x.id);return send(a.ok?200:409,a)}
   send(404,{why:'Нет такого адреса.'});
  }
 };
 await tick();
 const first=ask||!users.list().some(d=>d.role==='owner')?users.code('owner'):'',url='http://127.0.0.1:'+port+'/Enot.html';
 say('Енот работает: '+url+(first?'#code='+first:''));
 const v=keeper.view();if(v.dead||v.trouble)say(v.dead||v.trouble);
 if(v.dead&&v.stuck&&v.open)say(different);
 async function stop(){
  if(closing)return;closing=true;clearTimeout(timer);
  try{await running}catch{}
  const clean=keeper.stop();if(clean)stock.make(io.read());
  await new Promise(ok=>{server.close(ok);server.closeAllConnections()});
  try{if(JSON.parse(fs.readFileSync(lock,'utf8')).id===me)fs.unlinkSync(lock)}catch{}
  return clean;
 }
 return {port,url,code:first,keeper,stop,tick,users,stock};
}
function restore(from,to){
 if(fs.existsSync(to)&&fs.readdirSync(to).length)throw Error('Папка не пустая. Восстанавливаю только в новую.');
 const text=Keeper.restore(fs.readFileSync(from,'utf8'),Date.now());
 fs.mkdirSync(to,{recursive:true});whole(path.join(to,'journal.log'),text);
 return Keeper.read(text).s;
}
module.exports={serve,restore,copies,disk,observe,screen,unavailable,pageFor};
if(require.main===module)(async()=>{
 const args=process.argv.slice(2),opt=k=>{const i=args.indexOf('--'+k);return i<0?undefined:args[i+1]};
 if(args[0]==='restore'){const s=restore(args[1],args[2]);console.log('Восстановлено '+s.n+' записей, копия до '+new Date(s.restored.seen).toISOString()+'. Новые входы на паузе.');return}
 if(!args[0]||args[0].startsWith('--'))throw Error('Укажи папку для журнала.');
 let plan;
 if(opt('pair')){
  plan={symbol:Market.ticker(opt('pair')),tf:opt('tf')||'1h',risk:Number(opt('risk')||1)/100,refill:!args.includes('--no-refill')};
  if(!plan.symbol||!['5m','15m','1h','4h'].includes(plan.tf)||![.01,.02].includes(plan.risk))throw Error('Пара, интервал 5m, 15m, 1h или 4h, риск 1 или 2.');
 }
 const source=opt('source')||BINANCE,sped=opt('clock');
 if(source!==BINANCE&&!/^http:\/\/127\.0\.0\.1:\d+\/$/.test(source))throw Error('Учебный источник бывает только на этом компьютере.');
 if(sped&&source===BINANCE)throw Error('Ускорять часы можно только на учебном источнике.');
 // Учебные часы: настоящее начало, время биржи в этот миг, ускорение.
 const [t0,base,speed]=sped?sped.split(',').map(Number):[0,0,1];
 const s=await serve({dir:args[0],port:Number(opt('port')||8757),plan,source,speed,local:sped?()=>Math.round(base+(Date.now()-t0)*speed):Date.now,code:args.includes('--code')});
 for(const sig of ['SIGINT','SIGTERM','SIGHUP','SIGBREAK'])try{process.on(sig,()=>s.stop().then(ok=>process.exit(ok?0:1)))}catch{}
})().catch(e=>{console.error(e.message);process.exit(1)});
