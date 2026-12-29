'use strict';
// node chart-m1boundary.cjs Enot.html · exit 0 — граница соблюдена, 2 — нарушена
// Настоящие скрипты сборки, имитация DOM и HTTP. Сети и браузера нет.
const vm=require('node:vm'),fs=require('node:fs');
const raw=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(r=>r[1]);
// Только в памяти теста: доступ к внутренним load/market, чтобы проверить путь без кнопки.
const tail=scripts.at(-1).lastIndexOf('})();');
scripts[scripts.length-1]=scripts.at(-1).slice(0,tail)+
 'globalThis.probe={load,market,state:()=>JSON.stringify({f,symbol,source,requested,active,history,failures,end,n:rows.length,last:rows.at(-1),draft,lastMarketTime,cached:[...cache.keys()]}),job:()=>job};\n'+scripts.at(-1).slice(tail);
const NINE=['1m','3m','5m','15m','1h','4h','1d','1w','1M'];
const LABEL={'1m':'1 м','3m':'3 м','5m':'5 м','15m':'15 м','1h':'1 ч','4h':'4 ч','1d':'Д','1w':'Н','1M':'Мес'};
const BAD=['15s','30s','1s','2m','8h','','15M',' 15m','1m\n','toString','__proto__','constructor',undefined,null,15,['15m'],{}];
const M=60000,DAY=1440*M,MS={'1m':M,'3m':3*M,'5m':5*M,'15m':15*M,'1h':60*M,'4h':240*M,'1d':DAY,'1w':7*DAY};
const NOW=Date.UTC(2026,11,28,21,7,33);
const tick=()=>new Promise(r=>setImmediate(r));
function openAt(f,t){
 if(f==='1M'){const d=new Date(t);return Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),1)}
 const o=f==='1w'?3*DAY:0;return Math.floor((t+o)/MS[f])*MS[f]-o;
}
const shift=(f,t,n)=>{if(f!=='1M')return t+n*MS[f];const d=new Date(t);return Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+n,1)};
function start(){
 const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 const other={},calls=[];let timer=null,local=NOW,server=NOW,hold=null,release,offline=false,visibility;
 const document={hidden:false,addEventListener(n,f){if(n==='visibilitychange')visibility=f},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{constructor(...a){a.length?super(...a):super(local)}static now(){return local}}
 const fetch=async url=>{
  const u=new URL(url),path=u.pathname.split('/').at(-1),q=u.searchParams;
  calls.push([path,q.get('symbol'),q.get('interval')]);
  if(hold){const h=hold;hold=null;await h}
  if(offline)throw new TypeError('offline');
  let body;
  if(path==='time')body={serverTime:server};
  else if(path==='aggTrades')body=Array.from({length:1000},(_,i)=>({a:5000+i,T:server-(999-i)*1000,p:String(100+i%7)}));
  else{
   const f=q.get('interval'),end=openAt(f,server),p=q.get('symbol')==='ETHUSDT'?200:100;
   body=Array.from({length:61},(_,i)=>{const t=shift(f,end,i-60);return [t,p+i,p+i+8,p+i-1,p+i+2,1,shift(f,t,1)-1]});
  }
  return {status:200,ok:true,json:async()=>body};
 };
 const ctx=vm.createContext({localStorage:require('./chart-pause-test-storage.cjs').memoryStorage(),document,AbortController,crypto:require('node:crypto'),Date:Clock,setTimeout:(f,t)=>{if(t>=10000)timer={f,t};return timer},clearTimeout:id=>{if(id===timer)timer=null},setInterval(){},requestAnimationFrame(){},performance,fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 const h={ids,calls,probe:ctx.probe,timer:()=>timer,buttons:()=>ids.swPeriods.children,
  button:f=>ids.swPeriods.children.find(b=>b.dataset.frame===f),
  clock(l,s){local=l;server=s},offline(v){offline=v},hold(){hold=new Promise(r=>release=r)},release(){release()},
  hide(v){document.hidden=v;visibility()},
  // Всё, что видит пользователь, кроме строки причины отказа, плюс внутреннее состояние.
  shot:()=>JSON.stringify([ctx.probe.state(),...['Canvas','Heading','Meta','Price','Feed','Count','Tv','Wait','Note'].map(k=>[ids['sw'+k].innerHTML,ids['sw'+k].textContent,ids['sw'+k].href]),ids.swPeriods.children.map(b=>b['aria-pressed']),ids.swAuto['aria-pressed']])};
 return h;
}
let pass=0,fail=0;
const check=(name,ok,info='')=>{ok?pass++:fail++;console.log(ok?'PASS':'FAIL',name,ok?'':info)};
const live=h=>/^Binance · получено/.test(h.ids.swFeed.textContent);
const agg=h=>h.calls.filter(c=>c[0]==='aggTrades').length;
async function refuse(name,h){
 for(const refresh of [false,true]){
  const bad=[];
  for(const period of BAD){
   const before=h.shot(),n=h.calls.length,t=h.timer(),j=h.probe.job();
   h.ids.swStatus.textContent='';
   await h.probe.load(period,refresh);await tick();
   if(h.shot()!==before||h.calls.length!==n||h.timer()!==t||h.probe.job()!==j||j?.signal.aborted||!/M1 и старше/.test(h.ids.swStatus.textContent))
    bad.push(JSON.stringify(period)+' → '+JSON.stringify(h.calls.slice(n)));
  }
  check(name+(refresh?' · refresh':' · выбор')+' · '+BAD.length+' значений',!bad.length,bad.slice(0,3).join('; '));
 }
}
(async()=>{
 let h=start();await tick();
 check('старт: BTC M15, только time и klines 15m',live(h)&&JSON.stringify(h.calls)==='[["time",null,null],["klines","BTCUSDT","15m"]]'&&h.ids.swHeading.textContent==='BTCUSDT.P · 15 м',JSON.stringify(h.calls));
 check('кнопки: ровно девять, M1 и старше',JSON.stringify(h.buttons().map(b=>[b.dataset.frame,b.textContent]))===JSON.stringify(NINE.map(f=>[f,LABEL[f]])),h.buttons().map(b=>b.dataset.frame).join());
 for(const f of ['15s','30s'])if(h.button(f)){
  await h.button(f).onclick();await tick();
  check('нажатие видимой кнопки '+f+' не ведёт к сделкам',agg(h)===0,h.ids.swHeading.textContent+' · запросов aggTrades '+agg(h));
 }
 h=start();await tick();
 for(const f of NINE){
  const n=h.calls.length;await h.button(f).onclick();await tick();
  check('рынок '+f,live(h)&&JSON.stringify(h.calls.slice(n))===JSON.stringify([['time',null,null],['klines','BTCUSDT',f]])&&h.ids.swHeading.textContent==='BTCUSDT.P · '+LABEL[f]&&h.buttons().filter(b=>b['aria-pressed']==='true').map(b=>b.dataset.frame).join()===f&&/data-open=/.test(h.ids.swCanvas.innerHTML)&&/BTCUSDT · 162 USDT/.test(h.ids.swPrice.textContent)&&h.timer()?.t===10000,JSON.stringify([h.calls.slice(n),h.ids.swStatus.textContent]));
 }
 h=start();await tick();await h.button('5m').onclick();
 await refuse('отказ при включённом рынке',h);
 let n=h.calls.length;await h.timer()?.f();
 check('после отказа авторежим продолжает M5',live(h)&&JSON.stringify(h.calls.slice(n))==='[["time",null,null],["klines","BTCUSDT","5m"]]',JSON.stringify(h.calls.slice(n)));
 h.hide(true);await refuse('отказ при скрытой вкладке',h);n=h.calls.length;h.hide(false);await tick();
 check('возврат во вкладку обновляет M5',live(h)&&h.calls.at(-1)[2]==='5m'&&h.calls.length===n+2,JSON.stringify(h.calls.slice(n)));
 h.hold();const wait=h.button('1h').onclick();await tick();
 await refuse('отказ во время загрузки H1',h);
 h.release();await wait;await tick();
 check('начатая загрузка H1 завершилась',live(h)&&/1 ч/.test(h.ids.swHeading.textContent),h.ids.swHeading.textContent);
 h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();
 await refuse('отказ на паузе после смены пары',h);
 h.ids.swAuto.onclick();await tick();
 check('ETH H1 после отказов',live(h)&&h.ids.swHeading.textContent==='ETHUSDT.P · 1 ч'&&/ETHUSDT/.test(h.ids.swPrice.textContent),h.ids.swHeading.textContent);
 h.offline(true);await h.ids.swRefresh.onclick();
 check('обрыв: цена убрана, график остался, непрозрачный отказ без авто retry',/Нет свежих.*остановлено/.test(h.ids.swFeed.textContent)&&h.ids.swPrice.textContent===''&&!h.timer());
 await refuse('отказ при обрыве связи',h);h.offline(false);
 h.ids.swAuto.onclick();await tick(); // Explicit restart after unknown transport refusal.
 await h.button('1m').onclick();const good=h.ids.swMeta.textContent;
 h.clock(NOW+5*M,NOW-5*M);await h.ids.swRefresh.onclick();
 check('M1: устаревшее время отклонено',/Нет свежих/.test(h.ids.swFeed.textContent)&&h.ids.swPrice.textContent===''&&h.ids.swMeta.textContent===good&&!/data-open=/.test(h.ids.swCanvas.innerHTML));
 h.clock(NOW+M,NOW+M);await h.ids.swRefresh.onclick();
 check('M1: свежие данные вернулись, свеча сдвинулась',live(h)&&h.ids.swMeta.textContent!==good);
 h.ids.swArchive.onclick();n=h.calls.length;
 await refuse('отказ в архиве',h);
 let ok=true;for(const f of NINE){await h.button(f).onclick();ok&&=/^Архив TradingView/.test(h.ids.swMeta.textContent)&&h.ids.swHeading.textContent==='BTCUSDT.P · '+LABEL[f]}
 check('архив: девять интервалов без запросов',ok&&h.calls.length===n);
 const reads=[];for(const f of ['15s','30s','1s','2m','toString',undefined])await h.probe.market('BTCUSDT',f,async p=>{reads.push(f+':'+p);return p==='time'?{serverTime:NOW}:[]}).catch(()=>{});
 check('market() отклоняет те же интервалы до чтения',!reads.length,reads.join(' '));
 check('ни одного aggTrades за сценарий',agg(h)===0,String(agg(h)));
 const text=raw.replace(/<(script|style)[\s\S]*?<\/\1>/g,'');
 check('в тексте экрана нет обещания секундных свечей',!/секундн/i.test(text));
 console.log(pass+'/'+(pass+fail));if(fail)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
