# HQ-CHART-01-QA · answered

25.12.2026 · Светочка · [Запрос №31](https://github.com/myenotshop/Crypto/pull/31) · проверен радар `c51f5757c1fa5faae48547cd33c5058b3d5258a2`. Только синтетика на изолированной копии, код репозитория не менялся.

**Итог.** Порядок событий, смена пары и время доступности в выгрузке верны. Но `confirmed` не доказывает, что ранний сигнал дожил до закрытия: в случайной сверке цена между сообщениями уходила обратно у 1673 из 8838 подтверждений. До связки с журналом (LINK-02) читать `confirmed` как «сигнал виден раньше и пересечение есть на закрытии», не как «держался непрерывно».

## Найдено

| № | Вход | Наблюдение | Ожидание |
|---|---|---|---|
| 1 | Закрытие минуты T по 112, `confirmed`. Затем второе закрытие той же минуты по 98 | `unknown` записан на минуту T+1. Подтверждение T в выгрузке не отозвано | `unknown` на саму минуту T |
| 2 | Раннее ↑ по 112, следующие сообщения снова 112, но минимум минуты `k.l` упал с 99 до 90 | `early`, `confirmed`. Отмена между сообщениями видна в данных, но не читается | `unknown`, затем новое `early` |
| 3 | SMA9 выше SMA50, одна минута закрылась на равенстве, далее снова выше | Новое `early` ↑, хотя стороны «ниже» не было | Нет события. Это вопрос определения, см. ниже |
| 4 | Сообщения на 0 и 90 мс, кадры на 100 и 116 мс | В статистике 26 мс, первое сообщение ждало 116. Вытесненные обновления выпадают, поэтому под нагрузкой p95 и p99 занижены | 116 мс |
| 5 | «Стоп» через 100 мс после закрытия, до первого сообщения новой минуты | Последняя запись `confirmed`, конца наблюдения в выгрузке нет | `unknown` на новую минуту |
| 6 | Раннее на 1-й секунде, поток замолчал, решение на 11-й | В выгрузке активное `early`, `unknown` появляется на 13-й. Время последнего сообщения не сохраняется | Хранить `lastExchange` |

№3: в FOCUS.md сказано, что равенство не считается пересечением, а переход «равно → выше» считается. Если такое пересечение нужно, правку №3 не брать, а правило дописать.

## Подтверждено

- **Смена пары при отложенном кадре.** Старый кадр не рисуется, позднее сообщение старой пары игнорируется, у неё `unknown` и `frame: null`. У новой пары свой кадр.
- **Потеря закрытия.** Первое сообщение следующей минуты даёт `unknown`, опоздавшее закрытие уже не подтверждает. Точный повтор последнего сообщения событий не создаёт.
- **Пропуск больше 10 с.** До раннего: `partial`, `early`, последующая отмена сохраняется. После раннего: `partial`, `unknown`, новое `early`. Более поздний `confirmed` относится ко второму `early`.
- **Доступность.** 4115 случайных моментов решения на собранной странице: события с `local` раньше решения совпали с тем, что выгружалось в тот момент. Расхождений 0.
- **Видимые сообщения.** 20 000 случайных минут сверены с отдельно написанным эталоном, расхождений 0. Ошибки №1–6 лежат вне этого эталона.

## Границы

- Доля 1673 из 8838 (19%) получена при искусственной цене и потере от 0 до 90% сообщений. Это не частота на рынке.
- **Правка №2 помогает мало.** Она ловит только новый экстремум минуты: 333 лишних обрыва, все верные, но ложных подтверждений осталось 1668 из 8837. Для непрерывности нужен более плотный поток сделок либо запись наибольшего пропуска между сообщениями.
- Пропуск начала до 10 с включительно не помечается: первое сообщение на 10 000 мс даёт `early` без `partial`, на 10 001 мс уже с ним.
- `frame: null` не значит «не показано». Если следующее сообщение пришло до кадра, событие попадает в список на экране, а в выгрузке кадра нет. Если кадры реже сообщений, график рисуется, а замеров 0. Эти два случая правка не меняет.
- Все задержки здесь заданы тестом. **Фактическая задержка устройства не измерялась**, как и живой Binance, Windows, Tiger и VPS. Ветку LINK-02 не проверяла.
- Расход лимита из этого запуска не виден.

**Счёт.** Штатные тесты 69 из 69 до и после правки. Мой набор из 11: на c51f575 проходят 5, падают №1–6. С правкой на копии 11 из 11.

## Предлагаю

Взять правки №1, 4, 5 и 6, решить определение №3, а в LINK-02 передавать `confirmed` с оговоркой о непрерывности. №2 полезна как дополнение, но не как решение.

## Воспроизведение

Из `screener/radar` версии c51f575, Node 22: `node --test путь/qa.test.js`. Правка: из корня `patch -p1 < fix.patch`, затем в `screener/radar` выполнить `node build.js`.

<details><summary>qa.test.js</summary>

```js
'use strict';
// Из screener/radar: node --test путь/qa.test.js
const {test}=require('node:test'),A=require('node:assert/strict'),fs=require('fs'),vm=require('vm'),path=require('path');
const F=require(path.resolve('focus.js')),M=60000,T=1800000000000,S='STRKUSDT';
const base=()=>({T,c:Array(42).fill(100).concat(Array(8).fill(99))}); // SMA9 ниже SMA50
const msg=(v,t,x=false,o={})=>({e:'kline',s:o.s||S,E:T+t,k:{t:o.bar??T,T:(o.bar??T)+M-1,x,s:o.s||S,i:'1m',c:String(v),...(o.h?{h:String(o.h),l:String(o.l)}:{})}});
const run=(m,...a)=>{const d=msg(...a);return m.ingest(d,d.E+24)};
const st=u=>u?u.events.map(e=>e.status):null;
function page(){ // настоящая собранная страница, имитация сети, кадров и часов
 const el={},ws=[],q=[],tm=new Map();let id=0,now=T+500,blob;
 class WS{constructor(){ws.push(this)}send(){}close(){this.closed=1}}
 class D extends Date{static now(){return now}}
 const doc={hidden:false,addEventListener(){},createElement:()=>({click(){}}),getElementById:k=>el[k]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})}};
 const c=vm.createContext({document:doc,WebSocket:WS,Date:D,AbortController,URL:{createObjectURL:()=>'',revokeObjectURL(){}},Blob:class{constructor(a){blob=a[0]}},
  requestAnimationFrame:f=>q.push(f),performance:{now:()=>now-T,timeOrigin:T},setInterval(){},setTimeout(f,ms){tm.set(++id,[now+ms,f]);return id},clearTimeout(k){tm.delete(k)}});
 for(const [,s] of fs.readFileSync('Enot-Radar.html','utf8').matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s,c);
 c.input={T,local:now,now,res:[[S,base()],['SOLUSDT',base()]]};vm.runInContext('snap=input;running=true',c);
 return {el,ws,doc,at(t){for(const [k,[w,f]] of [...tm])if(w<=T+t){tm.delete(k);now=w;f()}now=T+t},
  pick(s=S){el.rows.onclick({target:{dataset:{focus:s}}});return ws.at(-1)},
  put(w,...a){w.onmessage?.({data:JSON.stringify(msg(...a))})},frame(){for(const f of q.splice(0))f()},
  out(){el.focusExport.onclick();return JSON.parse(blob).events}};
}
// --- расхождения
test('1 спорное закрытие отзывает подтверждение своей минуты',()=>{
 const m=F.model(S,base());run(m,112,1000);for(let i=9;i<60;i+=9)run(m,112,i*1000);
 A.deepEqual(st(run(m,112,60000,true)),['confirmed']);
 const u=run(m,98,60001,true);
 A.ok(u.events.some(e=>e.status==='unknown'&&e.bar===T),JSON.stringify(u.events));
});
test('2 новый минимум между сообщениями рвёт сигнал',()=>{
 const m=F.model(S,base()),o={h:112,l:99};run(m,99,500,false,{h:99,l:99});A.deepEqual(st(run(m,112,1000,false,o)),['early']);
 const all=[];for(let i=9;i<60;i+=9)all.push(...st(run(m,112,i*1000,false,{h:112,l:i<18?99:90})));
 A.ok(all.includes('unknown'),'l упал до 90, а выгрузка: '+all.concat(st(run(m,112,60000,true,{h:112,l:90}))));
});
test('3 касание равенства не создаёт пересечения',()=>{
 const c=Array(41).fill(100).concat(Array(9).fill(101)),m=F.model(S,{T,c});A.equal(F.side(c),1);
 // подобрать цену закрытия, при которой SMA9 = SMA50 в пределах допуска кода
 let lo=1,hi=101;for(let i=0;i<200;i++){const v=(lo+hi)/2;F.side(c.slice(1).concat(v))>0?hi=v:lo=v}
 A.equal(F.side(c.slice(1).concat(lo)),0,'равенство не найдено');
 A.deepEqual(st(run(m,lo,1000)),[]);for(let i=9;i<60;i+=9)run(m,lo,i*1000);A.deepEqual(st(run(m,lo,60000,true)),[]);
 A.deepEqual(st(run(m,120,60500,false,{bar:T+M})),[]);
 A.deepEqual(st(run(m,120,61000,false,{bar:T+M})),[],'сторона ни разу не была вниз');
});
test('4 вытесненный кадр не занижает задержку',()=>{
 let now=0,r;const q=[],m=F.meter(f=>q.push(f),()=>now,()=>true,s=>r=s);
 const a={received:0};m.submit(a,()=>{});now=90;m.submit({received:90},()=>{});
 for(const t of [100,116]){now=t;for(const f of q.splice(0))f()}
 A.equal(r.p95,116,'первое сообщение ждало 116 мс, в статистике '+r.p95);
});
test('5 остановка сразу после закрытия оставляет границу',()=>{
 const p=page(),w=p.pick();for(let i=1;i<60;i+=9){p.at(i*1000);p.put(w,112,i*1000)}
 p.at(60000);p.put(w,112,60000,true);p.at(60100);p.el.focusStop.onclick();
 A.equal(p.out().at(-1).status,'unknown');
});
test('6 обрыв сообщает время последнего сообщения',()=>{
 const p=page(),w=p.pick();p.at(1000);p.put(w,112,1000);p.at(11000);A.deepEqual(p.out().map(e=>e.status),['early']);
 p.at(14000);const e=p.out().at(-1);A.equal(e.status,'unknown');A.equal(e.tick.local,T+13000);A.equal(e.tick.lastExchange,T+1000);
});
// --- контроли
test('7 смена пары при отложенном кадре',()=>{
 const p=page(),w=p.pick(),old=w.onmessage;p.at(1000);p.put(w,112,1000);p.frame();const n=p.pick('SOLUSDT');
 p.at(1100);old({data:JSON.stringify(msg(98,1100))});p.put(n,112,1100,false,{s:'SOLUSDT'});p.at(1116);p.frame();p.at(1132);p.frame();
 const e=p.out();A.deepEqual(e.map(x=>[x.symbol,x.status]),[[S,'early'],[S,'unknown'],['SOLUSDT','early']]);
 A.equal(e[0].tick.frame,null);A.equal(e[2].tick.frameMs,32);A.match(p.el.focusText.textContent,/SOLUSDT/);
});
test('8 потеря закрытия, повтор и неполная минута',()=>{
 let m=F.model(S,base());run(m,112,1000);A.equal(run(m,112,1000),null);for(let i=9;i<60;i+=9)run(m,112,i*1000);
 A.deepEqual(st(run(m,112,60100,false,{bar:T+M})),['unknown']);A.equal(run(m,112,60200,true),null);
 m=F.model(S,base());A.deepEqual(st(run(m,112,10001)),['partial','early']);
 m=F.model(S,base());A.deepEqual(st(run(m,112,10000)),['early']); // порог: до 10 с пропуск начала не помечен
});
test('9 пропуск до и после раннего пересечения',()=>{
 let m=F.model(S,base());run(m,99,1000);A.deepEqual(st(run(m,112,12000)),['partial','early']);
 A.deepEqual(st(run(m,98,13000)),['cancelled']);
 m=F.model(S,base());run(m,112,1000);A.deepEqual(st(run(m,112,12000)),['partial','unknown','early']);
 for(let i=20;i<60;i+=9)run(m,112,i*1000);A.deepEqual(st(run(m,112,60000,true)),['confirmed']); // относится ко второму early
});
test('10 граница: событие показано в списке, а в выгрузке frame=null',()=>{
 const p=page(),w=p.pick();p.at(1000);p.put(w,112,1000);p.at(1010);p.put(w,113,1010);
 p.at(1016);p.frame();p.at(1032);p.frame();
 A.match(p.el.focusLog.textContent,/Предварительно/);A.equal(p.out()[0].tick.frame,null);
});
test('11 граница: кадр реже сообщений, рисуем, но замеров нет',()=>{
 const p=page(),w=p.pick();for(let i=1;i<=20;i++){p.at(1000+i*250);p.put(w,112+i/10,1000+i*250);p.frame()}
 A.match(p.el.focusText.textContent,/предварительно/);A.match(p.el.focusSpeed.textContent,/нужны новые кадры/);
});
```
</details>

<details><summary>Минимальная правка, fix.patch</summary>

```diff
--- a/screener/radar/focus.js
+++ b/screener/radar/focus.js
@@ -15,7 +15,9 @@
  function model(symbol,base){
    if(!base||!Number.isSafeInteger(base.T)||base.T%M||!Array.isArray(base.c)||
       base.c.length<50||!base.c.every(validPrice))throw Error('Неполный ряд М1');
-   let values=base.c.slice(-50),bar=base.T,prev=side(values),pending=0,lastE=-1,last=null;
+   let values=base.c.slice(-50),bar=base.T,prev=0,pending=0,lastE=-1,last=null;
+   for(let i=base.c.length;i>=50&&!prev;i--)prev=side(base.c.slice(i-50,i));
+   let hi=null,lo=null;
    let uncertain=false,ended=false,observed=false;
    function gap(){
      if(ended)return [];
@@ -29,7 +31,7 @@
         !Number.isSafeInteger(d.E)||d.E<k.t||!Number.isFinite(now)||d.E>now+2000||
         !/^\d+(\.\d+)?$/.test(k.c)||!validPrice(+k.c))return {events:gap(),bad:true};
      if(k.t<bar){
-       if(k.x&&k.t===bar-M&&+k.c!==values.at(-1))return {events:gap(),bad:true};
+       if(k.x&&k.t===bar-M&&+k.c!==values.at(-1))return {events:[{status:'unknown',dir:0,bar:k.t},...gap()],bad:true};
        return null;
      }
      if(k.t!==bar||now-d.E>10000||d.E-k.t> M+10000||
@@ -47,6 +49,14 @@
      observed=true;lastE=d.E;last=v;
      const next=values.slice(1).concat(v),dir=side(next);
      const candidate=dir&&dir!==prev?dir:0;
+     const h=+k.h,l=+k.l;
+     if(validPrice(h)&&validPrice(l)){
+       const edge=pending>0?l:h,fresh=pending>0?lo!==null&&l<lo:hi!==null&&h>hi;
+       if(pending&&candidate===pending&&fresh&&side(values.slice(1).concat(edge))!==pending){
+         events.push({status:'unknown',dir:pending,bar});pending=0;
+       }
+       hi=h;lo=l;
+     }
      if(pending&&candidate!==pending){
        events.push({status:'cancelled',dir:pending,bar});
        pending=0;
@@ -57,7 +67,7 @@
      }
      const result={events,points:values.concat(v),bar,price:v,closed:k.x,uncertain};
      if(k.x){
-       values=next;bar+=M;prev=dir;pending=0;last=null;uncertain=false;observed=false;
+       values=next;bar+=M;prev=dir||prev;hi=lo=null;pending=0;last=null;uncertain=false;observed=false;
      }
      return result;
    }
@@ -66,10 +76,10 @@
  // Measure only an actual rendered revision. Hidden, superseded and stopped frames are excluded.
  function meter(raf,clock,visible,done){
    const samples=[];
-   let revision=0,discarded=0;
+   let revision=0,discarded=0,oldest=null;
    function submit(tick,render){
-     const id=++revision;
-     const skip=()=>{tick.frame=null;discarded++};
+     const id=++revision;oldest??=tick.received;
+     const skip=()=>{tick.frame=null;discarded++;if(!visible())oldest=null};
      raf(()=>{
        if(revision!==id||!visible())return skip();
        render();tick.domMs=clock()-tick.received;
@@ -77,12 +87,12 @@
          if(revision!==id||!visible())return skip();
          const t=clock();
          tick.frame=t;tick.frameMs=t-tick.received;
-         samples.push(tick.frameMs);if(samples.length>500)samples.shift();
+         samples.push(t-oldest);oldest=null;if(samples.length>500)samples.shift();
          done({n:samples.length,p95:quantile(samples,.95),p99:quantile(samples,.99),discarded});
        });
      });
    }
-   return {submit,cancel(){revision++},samples};
+   return {submit,cancel(){revision++;oldest=null},samples};
  }
  return {model,meter,quantile,side};
 })();
@@ -110,8 +120,8 @@
      a.ws.onmessage=a.ws.onerror=a.ws.onclose=a.ws.onopen=null;
      try{a.ws.close()}catch{}
    }
-   if(a.model.seen||a.model.pending||a.failed){
-     for(const event of a.model.gap())record(a.symbol,event,{exchange:null,local:Date.now(),reason});
+   if(a.lastE||a.failed){
+     for(const event of a.model.gap())record(a.symbol,event,{exchange:null,lastExchange:a.lastE??null,local:Date.now(),reason});
    }
    $('focusStop').disabled=true;
    $('focusPlot').hidden=true;
@@ -162,6 +172,7 @@
        if(!d||d.code!==undefined)return die();
        const update=a.model.ingest(d,exchangeNow());
        if(!update)return;
+       a.lastE=d.E;
        tick.exchange=d.E;tick.price=update.price;
        for(const event of update.events)record(symbol,event,tick);
        if(update.bad)return die();
```
</details>

<details><summary>Случайная сверка минут, random.js: зёрна 1 и 2 по 10 000 минут</summary>

```js
'use strict';
// Из screener/radar: node путь/random.js
// Полный путь цены известен проверке, модель видит только часть сообщений.
const F=require(require('path').resolve('focus.js')),M=60000,T=1800000000000,S='X';
let seed=+process.argv[2]||31;const R=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const sg=(c)=>{const s=(n)=>c.slice(-n).reduce((a,b)=>a+b,0)/n,d=s(9)-s(50);return Math.abs(d)<1e-9?0:Math.sign(d)};
const r={runs:0,confirmed:0,falseConfirmed:0,spurious:0,mismatch:0,hidden:0};
for(let n=0;n<10000;n++){
 const flip=R()<.5?1:-1,c=Array(42).fill(100).concat(Array(8).fill(100-flip)),m=F.model(S,{T,c});
 const vol=6+R()*30;let v=100,h=v,l=v,pend=0,E0=0,last=-1,lastv=null;const path=[],ev=[],want=[];const drop=R()*.9;
 const prev=sg(c);let alive=true;
 for(let t=250;t<=M&&alive;t+=250){
  v=Math.max(20,Math.round((v+(R()-.5)*vol+(100+flip*8-v)*.03)*100)/100);h=Math.max(h,v);l=Math.min(l,v);path.push([t,v]);
  const x=t===M;if(!x&&R()<drop)continue;
  const d={e:'kline',s:S,E:T+t,k:{t:T,T:T+M-1,x,s:S,i:'1m',c:String(v),h:String(h),l:String(l)}};
  // эталон по видимым сообщениям, написан отдельно от модели
  const w=[],gap=(last<0?t:t-last)>10000;
  if(gap){if(!want.gapped)w.push('partial');want.gapped=1;if(pend){w.push('unknown');pend=0}}
  const s=sg(c.slice(1).concat(v)),cand=s&&s!==prev?s:0;
  if(pend&&!cand){w.push('cancelled');pend=0}
  if(cand)if(x)w.push(pend?'confirmed':'closeOnly');else if(!pend){pend=cand;w.push('early')}
  last=t;
  const u=m.ingest(d,d.E+20);if(!u||u.bad){alive=false;r.mismatch++;break}
  want.push(...w);for(const e of u.events)ev.push([e.status,t,e.dir]);
  if(R()<.2&&!x&&m.ingest(d,d.E+30)!==null)r.mismatch++;
 }
 r.runs++;if(ev.map(e=>e[0]).join()!==want.join())r[process.argv[3]?'hidden':'mismatch']++;
 const stays=(a,b,dir)=>path.every(([t,p])=>t<a||t>b||sg(c.slice(1).concat(p))===dir);
 let start=null;for(const [s,t,dir] of ev){
  if(s==='early')start=t;
  if(s==='confirmed'){r.confirmed++;if(!stays(start,t,dir))r.falseConfirmed++}
  if(s==='unknown'&&start&&stays(start,t,dir)&&!want.gapped)r.spurious++;
 }
}
console.log(JSON.stringify(r));
```
</details>

<details><summary>Сверка выгрузки, export.js: зерно 5, рядом нужен qa.test.js</summary>

```js
// Случайные моменты решения: выгрузка в момент решения должна быть началом поздней выгрузки
const src=require('fs').readFileSync(require('path').join(__dirname,'qa.test.js'),'utf8').split('// --- расхождения')[0];
eval(src.replace("'use strict';",'').replace(/^const /gm,'var ')); 
let seed=+process.argv[2]||31;const R=()=>{seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const strip=e=>JSON.stringify([e.symbol,e.status,e.dir,e.bar,e.tick.local,e.tick.exchange,e.tick.price]);
let bad=0,n=0,events=0,late=0,noframe=0;
for(let i=0;i<400;i++){const p=page();let w=p.pick(),s=S;const snaps=[];
 for(let t=1000;t<60000;t+=250+Math.floor(R()*3000)){p.at(t);
  if(R()<.05){s=s===S?'SOLUSDT':S;w=p.pick(s)}
  else{const lag=Math.min(t-1,Math.floor(R()*400));if(w)p.put(w,R()<.5?112:98,t-lag,false,{s})}
  if(R()<.7){p.at(t+16);p.frame()} if(R()<.5){p.at(t+32);p.frame()}
  if(p.el.focusExport.onclick&&R()<.3)snaps.push([T+t+33,p.out().map(strip)]);
 }
 const end=p.out();events+=end.length;
 for(const e of end){if(e.tick.exchange!==null&&e.tick.exchange>e.tick.local)late++;if(e.tick.frame===null)noframe++}
 for(const [cut,a] of snaps){n++;const b=end.filter(e=>e.tick.local<cut).map(strip);if(a.join()!==b.join())bad++}
}
console.log({decisions:n,events,bad,exchangeAfterLocal:late,noframe});
```
</details>

В `random.js` первый аргумент задаёт зерно. Для версии с правкой добавить второй аргумент `x`: тогда отличия от эталона считаются как `hidden`.
