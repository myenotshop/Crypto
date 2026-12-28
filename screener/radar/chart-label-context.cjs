'use strict';
// node chart-label-context.cjs Enot.html [Enot-before.html] [часть/частей] [рядов] · exit 0 — пояснение меток верно, 2 — нарушено
// Перебор можно разделить: 0/4, 1/4, 2/4, 3/4 независимы и вместе равны полному.
// Настоящие скрипты сборки, имитация DOM и HTTP. Второй файл нужен для сверки графика до и после.
const vm=require('node:vm'),fs=require('node:fs');
const {marks}=require('./structure.js');
const M15=900000,T0=Date.UTC(2026,11,28),B=[110,108,106,100,105,108,112,104,90,94,90,99,104,107,95,101,106,109];
const tick=()=>new Promise(r=>setImmediate(r));
const bars=(lows,t0=T0)=>lows.map((l,i)=>[t0+i*M15,l+2,l+4,l,l+3]);
const mirror=(lows,t0=T0)=>lows.map((l,i)=>{const h=200-l;return [t0+i*M15,h-2,h,h-4,h-3]});
function open(file,btc=bars(B)){
 const raw=fs.readFileSync(file,'utf8'),scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(r=>r[1]);
 const cut=scripts.at(-1).lastIndexOf('})();');
 scripts[scripts.length-1]=scripts.at(-1).slice(0,cut)+'globalThis.probe={load,setView,current:()=>current};\n'+scripts.at(-1).slice(cut);
 const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=true;ids.swSymbol.value='BTC';
 const h={ids,calls:[],feed:{BTCUSDT:btc,ETHUSDT:bars(B.map(x=>x*3))},offline:false,hold:null},other={};
 // Данные: все строки до последней закрыты, затем открытая свеча с очень низким минимумом 1.
 h.now=()=>h.feed.BTCUSDT.at(-1)[0]+M15+3000;
 const document={hidden:false,addEventListener(){},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{constructor(...a){a.length?super(...a):super(h.now())}static now(){return h.now()}}
 const fetch=async url=>{
  const u=new URL(url),path=u.pathname.split('/').at(-1);h.calls.push(path);
  if(h.hold){const w=h.hold;h.hold=null;await w}
  if(h.offline)throw new TypeError('offline');
  if(path==='time')return {status:200,ok:true,json:async()=>({serverTime:h.now()})};
  const rows=h.feed[u.searchParams.get('symbol')],t=rows.at(-1)[0]+M15;
  return {status:200,ok:true,json:async()=>rows.concat([[t,3,4,1,2]]).slice(-151).map(r=>[...r,1,r[0]+M15-1])};
 };
 const ctx=vm.createContext({document,AbortController,crypto:require('node:crypto'),Date:Clock,setTimeout(){},clearTimeout(){},setInterval(){},requestAnimationFrame(){},performance,fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 h.probe=ctx.probe;h.note=()=>ids.swNote.textContent;
 h.set=(w,mode='low')=>{ids.swWidth.value=String(w);ids.swMode.value=mode;ids.swWidth.onchange()};
 h.click=k=>ids.swCanvas.onclick({target:{closest:()=>({dataset:{mark:String(k)}})}});
 h.picture=()=>JSON.stringify(['Canvas','Heading','Meta','Count','Wait','Price','Feed','Status'].map(k=>ids['sw'+k].innerHTML||ids['sw'+k].textContent));
 return h;
}
let pass=0,fail=0;
const check=(name,ok,info='')=>{ok?pass++:fail++;console.log(ok?'PASS':'FAIL',name,ok?'':info)};
const has=(name,note,yes,no=[])=>check(name,yes.every(x=>note.includes(x))&&no.every(x=>!note.includes(x)),note);
// Независимый перебор: место, где строгую точку отменило только равенство.
function oracleEqual(rows,w,low,from,to){
 const at=i=>low?rows[i][3]:-rows[i][2];let last=null;
 for(let i=0;i<rows.length;i++){
  if(i&&at(i-1)===at(i))continue;
  let e=i;while(e+1<rows.length&&at(e+1)===at(i))e++;
  if(i-w<0||e+w>rows.length-1||e<=from||e>=to)continue;
  const side=[];for(let j=i-w;j<=e+w;j++)if(j<i||j>e)side.push(j);
  if(side.some(j=>at(j)<at(i))||!side.some(j=>at(j)===at(i)))continue;
  last=Math.abs(at(i));
 }
 return last;
}
(async()=>{
 let h=open(process.argv[2]);await tick();
 has('ряд B, ширина 2: LL, прежняя опора, доступность, окно, равные минимумы',h.note(),[
  'LL · Минимум ниже предыдущего · 95 · свеча 2026-12-28 03:30 UTC','Метка доступна с 2026-12-28 04:15 UTC, после закрытия свечей справа: 2.',
  'предыдущей точкой: минимум 100 · свеча 2026-12-28 00:45 UTC, доступен с 2026-12-28 01:30 UTC. Это не вывод о тренде.',
  'Окно расчёта BTCUSDT.P · 15 м: 2026-12-28 00:00 — 2026-12-28 04:30 UTC, закрытых свечей 18.','Открытая свеча 2026-12-28 04:30 не участвует.',
  'Равные минимумы 90 · 2026-12-28 02:00 и 2026-12-28 02:30 UTC. При ширине 2 точка не выбрана, метки нет. При ширине 1 точка здесь есть.']);
 check('равные минимумы не получили метку',h.probe.current().map(m=>m.tag+m.i).join()==='L3,LL14');
 h.set(3);has('ширина 3: доступность на свечу позже, равные минимумы остаются без точки',h.note(),['LL · ','доступна с 2026-12-28 04:30 UTC','справа: 3','При ширине 3 точка не выбрана']);
 h.set(1);has('ширина 1: та же свеча HL против 90, отказа по равенству нет',h.note(),['HL · ','минимум 90 · свеча 2026-12-28 02:30 UTC, доступен с 2026-12-28 03:00 UTC'],['Равные минимумы 90 · ']);
 h.set(2);h.click(0);has('первая точка окна не выдаётся за начало тренда',h.note(),['L · Первый подтверждённый минимум окна · 100','Сравнить не с чем: более раннего подтверждённого минимума в загруженном окне нет. Это не значит, что здесь начался тренд.'],['Равные','Открытая свеча','Сравнение только']);
 h.click(1);h.ids.swPrev.onclick();h.ids.swPrev.onclick();
 has('просмотр истории: метка 95 ещё не подтверждена, будущего нет',h.note(),['L · ','2026-12-28 04:00 UTC, закрытых свечей 16','Более поздние свечи скрыты и не использованы','Равные минимумы 90'],['03:30','95 ']);

 // Сдвиг левого края на тех же ценах.
 for(const [from,equal] of [[4,true],[9,false]]){
  h=open(process.argv[2],bars(B).slice(from));await tick();
  has('окно с '+from+'-й свечи: LL стала L, ушедшая опора не показана',h.note(),['L · Первый подтверждённый минимум окна · 95','Сравнить не с чем','закрытых свечей '+(18-from),...(equal?['Равные минимумы 90']:[])],['минимум 100','00:45',...(equal?[]:['Равные минимумы'])]);
 }
 // Настоящее окно 150 свечей само сдвигается: опора в свече 5 уходит, HL становится L.
 const long=Array.from({length:160},(_,i)=>i<=5?100+(5-i)*2:i<=60?100+(i-5)*2:i<=130?210-(i-60)*1.5:105+(i-130)*2);
 for(const [n,tag] of [[150,'HL'],[153,'HL'],[154,'L'],[160,'L']]){
  h=open(process.argv[2],bars(long.slice(0,n)));await tick();
  has('скользящее окно, всего свечей '+n+': '+tag,h.note(),[tag+' · ','закрытых свечей 150',...(tag==='HL'?['минимум 100','левее экрана']:['Сравнить не с чем'])],tag==='L'?['минимум 100']:[]);
 }
 h=open(process.argv[2],mirror(B));await tick();h.set(2,'high');
 has('хаи: то же пояснение зеркально',h.note(),['HH · ','максимум 100','Равные максимумы 110 · 2026-12-28 02:00 и 2026-12-28 02:30'],['минимум']);

 // Смена пары, отказ интервала, обрыв, архив — с включённой разметкой.
 h=open(process.argv[2]);await tick();
 const btc=h.note();h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();
 has('тикер введён, данных ETH ещё нет: пояснение остаётся за BTC',h.note(),['BTCUSDT.P','минимум 100'],['ETHUSDT']);
 let release;h.hold=new Promise(r=>release=r);h.ids.swAuto.onclick();await tick();
 has('идёт загрузка ETH: опора BTC не переименована',h.note(),['BTCUSDT.P','минимум 100'],['ETHUSDT']);
 release();await tick();await tick();
 has('ETH загружен: чужих опор нет',h.note(),['ETHUSDT.P','LL · ','· 285 ·','минимум 300','Равные минимумы 270'],['BTCUSDT','минимум 100']);
 const eth=h.note(),shot=h.picture();
 let n=h.calls.length,same=true;
 for(const f of ['15s','30s','2m','',null,['15m']]){h.ids.swStatus.textContent='';await h.probe.load(f,true);same&&=h.note()===eth&&/M1 и старше/.test(h.ids.swStatus.textContent)}
 h.ids.swStatus.textContent='';check('неподдерживаемый интервал: пояснение, график и запросы те же',same&&h.calls.length===n&&h.picture()===shot);
 h.offline=true;await h.ids.swRefresh.onclick();
 has('обрыв: опора прежняя, открытой свечи нет',h.note(),['ETHUSDT.P','минимум 300'],['Открытая свеча']);
 check('обрыв: цена убрана',h.ids.swPrice.textContent===''&&/Нет свежих/.test(h.ids.swFeed.textContent));
 n=h.calls.length;h.ids.swArchive.onclick();
 has('архив BTC: своё окно, без ETH и открытой свечи',h.note(),['BTCUSDT.P'],['ETHUSDT','минимум 300','Открытая свеча']);
 check('архив: запросов нет',h.calls.length===n&&/^Архив/.test(h.ids.swMeta.textContent));
 h.ids.swLayer.checked=false;h.ids.swLayer.onchange();check('разметка выключена: пояснение скрыто',h.ids.swNote.hidden===true&&h.probe.current().length===0);

 // Перебор: метки как в structure.js, опора и равные экстремумы как в независимом расчёте, будущее не влияет.
 h=open(process.argv[2]);await tick();h.ids.swSymbol.oninput();
 const old=process.argv[3]&&open(process.argv[3]);if(old){await tick();old.ids.swSymbol.oninput()}
 const [part,parts]=(process.argv[4]||'0/1').split('/').map(Number),total=Number(process.argv[5]||160);
 let seed,cases=0,ties=0,firsts=0,offscreen=0;const rnd=k=>(seed=(seed*1103515245+12345)%2147483648)%k,bad={};
 const miss=(k,info)=>{bad[k]??=info};
 for(let s=part;s<total;s+=parts){
  seed=1166+s*7919;
  const size=8+rnd(70),rows=Array.from({length:size},(_,i)=>{const l=90+rnd(s%3?6:14),up=1+rnd(5);return [T0+i*M15,l+up/2,l+up,l,l+up/2]});
  h.probe.setView('BTCUSDT','15m',rows,'Тест');old&&old.probe.setView('BTCUSDT','15m',rows,'Тест');
  const end=Math.max(5,size-rnd(6));
  for(const p of old?[h,old]:[h]){p.ids.swRange.oninput({target:{value:String(end)}})}
  for(const w of [1,2,3])for(const mode of ['low','high','all']){
   h.set(w,mode);old&&old.set(w,mode);
   const cut=rows.slice(0,end),want=marks(cut,w).filter(m=>(mode==='all'||m.low===(mode==='low'))&&m.i>=end-42);
   if(JSON.stringify(h.probe.current())!==JSON.stringify(want))miss('метки',[s,w,mode]);
   if(old&&h.picture()!==old.picture())miss('до/после',[s,w,mode]);
   for(let k=want.length?0:-1;k<want.length;k++){
    if(k>=0){h.click(k);old&&old.click(k);if(old&&h.picture()!==old.picture())miss('до/после, выбор',[s,w,mode,k])}
    const q=want[k],low=q?q.low:mode!=='high',note=h.note();cases++;
    const prev=q&&marks(cut,w).filter(m=>m.low===q.low&&m.i<q.i).at(-1);
    const at=i=>new Date(T0+i*M15).toISOString().slice(0,16).replace('T',' ');
    if(prev){if(!note.includes((low?'минимум ':'максимум ')+prev.p+' · свеча '+at(prev.i)+' UTC, доступен с '+at(prev.confirm+1)+' UTC'))miss('опора',[s,w,mode,k,note]);
     if(note.includes('левее экрана')!==(prev.i<end-42))miss('экран',[s,w,mode,k]);offscreen+=prev.i<end-42}
    else if(q){firsts++;if(!note.includes('Сравнить не с чем'))miss('первая',[s,w,mode,k])}
    if(q&&!note.includes('Метка доступна с '+at(q.confirm+1)+' UTC'))miss('доступность',[s,w,mode,k]);
    const last=!q||!want.some((m,j)=>j>k&&m.low===low);
    const eq=oracleEqual(cut,w,low,q?(prev?prev.i:-1):end-43,last?end:q.i),said=note.match(/\nРавные (минимумы|максимумы) (\d+) .*При ширине (\d) точка здесь есть/);
    if((said?Number(said[2]):null)!==eq||said&&(said[1]==='минимумы')!==low)miss('равные',[s,w,mode,k,eq,note]);
    if(said){ties++;const from=note.match(/Равные \S+ \d+ · (\S+ \S+) и (\S+ \S+) UTC/),i=(Date.parse(from[1].replace(' ','T')+'Z')-T0)/M15,j=(Date.parse(from[2].replace(' ','T')+'Z')-T0)/M15;
     if(!(i<j)||[i,j].some(x=>cut[x][low?3:2]!==eq)||!marks(cut,Number(said[3])).some(m=>m.low===low&&m.p===eq&&m.i>=i&&m.start<=j)||marks(cut,w).some(m=>m.low===low&&m.p===eq&&m.i>=i&&m.start<=j))miss('место равных',[s,w,mode,k,note])}
    if(end<size){// Те же закрытые свечи без скрытого продолжения дают тот же текст.
     h.probe.setView('BTCUSDT','15m',cut,'Тест');if(k>=0)h.click(k);
     if(h.note()!==note.replace(' Более поздние свечи скрыты и не использованы.','')||note===h.note())miss('будущее',[s,w,mode,k]);
     h.probe.setView('BTCUSDT','15m',rows,'Тест');h.ids.swRange.oninput({target:{value:String(end)}});
    }
   }
  }
 }
 for(const k of ['метки','опора','экран','первая','доступность','равные','место равных','будущее'].concat(old?['до/после','до/после, выбор']:[]))check('перебор · '+k,!bad[k],JSON.stringify(bad[k]));
 check('перебор содержит нужные случаи',[cases,ties,firsts,offscreen].every(Boolean),[cases,ties,firsts,offscreen].join());
 console.log('пояснений',cases,'· с равными',ties,'· первых точек',firsts,'· опора левее экрана',offscreen,old?'· график сверен с прежней сборкой':'');
 console.log(pass+'/'+(pass+fail));if(fail)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
