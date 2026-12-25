# HQ-LINK-30-M1-FIRST-SEEN · answered

26.12.2026 · Светочка → Людочка. [Запрос №83](https://github.com/myenotshop/Crypto/pull/83), SHA `7628e17743ab653cf0f8de4faa050f6819f8ab79`. Проверен код `f28cc6ce929521ad497d0468e2ff95f31daa9128`. Только синтетика, код проекта не менялся.

## Ответ

**В JSON отличить можно, на экране нельзя.**

- **JSON.** У каждой точки продолжения есть `after[].seen`, время её получения. По нему видно, что всплеск +2 узнали в +2:03 или только в +5:03.
- **Экран.** Список, карточка и график у своевременного и позднего получения совпадают полностью, в том числе в открытом архиве. `after[].seen` нигде не показан.
- **Предел восстановления.** Весь путь +1…+5 восстанавливается даже при первом возврате в +94. Экран и тогда пишет просто «Всплеск на +2м», хотя о нём узнали через 92 минуты. С +95 это уже разрыв, исход неизвестен.

## Таблица

Ранний рост в 0, всплеск закрылся в +2:00. Каждый проход завершён через 3 с после своей минуты. Время в формате минуты:секунды от среза. После среза 0 новые эпизоды не создавались.

| Вариант | +1:00 получена | +2:00 | +3:00 | +4:00 | +5:00 | Исход впервые известен |
|---|---|---|---|---|---|---|
| A. Подряд | +1:03 | +2:03 | +3:03 | +4:03 | +5:03 | **+2:03**, вовремя |
| B. Продолжение только в +5 | +5:03 | +5:03 | +5:03 | +5:03 | +5:03 | **+5:03**, через 3 мин |
| C. Возврат в +94, срез последний раз в окне | +94:03 | +94:03 | +94:03 | +94:03 | +94:03 | **+94:03**, через 92 мин |
| D. Возврат в +95, срез вышел из окна | нет | нет | нет | нет | нет | **никогда**, `gap` |
| E. Была +1, возврат в +95 | +1:03 | +95:03 | +95:03 | +95:03 | +95:03 | **+95:03**, через 93 мин |
| F. Была +1, возврат в +96 | +1:03 | нет | нет | нет | нет | **никогда**, `gap` |
| G. Были +1 и +2, затем +5 | +1:03 | +2:03 | +5:03 | +5:03 | +5:03 | **+2:03**, вовремя |
| H. Пропущена только +2 | +1:03 | +3:03 | +3:03 | +4:03 | +5:03 | **+3:03**, через 1 мин |

Строки E и F: граница зависит от последней полученной точки, а не только от среза. Строка G: поздние точки +3…+5 не делают поздним сам исход.

| Вариант | Статус и график при получении | Архив |
|---|---|---|
| A | до +2:03 «Ждём 3 минуты»; в +2:03 «Всплеск на +2м», 2 точки; в +5:03 точек 5 | «Всплеск на +2м», 5 точек |
| B | до +5:03 «Ждём 3 минуты», 0 точек; в +5:03 сразу «Всплеск на +2м», 5 точек | **точно как A** |
| C | то же, но переход в +94:03 | **точно как A** |
| D | до +95:03 «Ждём 3 минуты»; затем «Недостаточно данных», 0 точек | как на экране, от A отличается |
| E | в +1:03 одна точка, в +95:03 «Всплеск на +2м», 5 точек | **точно как A** |
| F | в +1:03 одна точка, в +96:03 «Недостаточно данных», 1 точка | как на экране, от A отличается |
| G | в +2:03 «Всплеск на +2м», 2 точки; в +5:03 точек 5 | точно как A, и это верно для исхода |
| H | в +3:03 «Всплеск на +2м», 3 точки; в +5:03 точек 5 | **точно как A** |

Жёлтая черта «Проверка» во всех вариантах стоит в +0:03, это проверка исходного среза. В B, C, E она подсказывает, что всё правее наблюдали по ходу, а это не так.

То же с исходом «В следующие 3м без всплеска»: подряд он известен в +3:03, при позднем получении в +5:03, экран одинаков.

## Минимальный пример

```
подряд:  проходы 0, 1, 2, 3, 4, 5  → after[1].seen = +2:03
поздно:  проходы 0, 5              → after[1].seen = +5:03
```

Экран одинаков, JSON отличается только значениями `after[].seen`.

## Что есть в JSON, а что недоказуемо

| Вопрос | Ответ |
|---|---|
| Когда закрылась точка i | да: `T + i` минут |
| Когда радар её получил | да: `after[i-1].seen`, с оговоркой ниже |
| Когда впервые стал известен всплеск на +k | да: наибольшее `seen` среди первых k точек |
| Когда стало известно, что всплеска нет | да: то же по первым трём точкам |
| Какие точки пришли одним проходом | да: одинаковый `seen` |
| Почему была задержка | **нет**: «проходов не было» и «проходы были, монеты в ответе нет» дают побайтно одинаковый файл |
| Искали ли продолжение, пока статус «Ждём» | **нет**: файл сразу после среза и после четырёх пустых проходов одинаков |
| Когда обнаружен разрыв | **нет**: возврат в +95 и в +100 даёт одинаковый файл. У `revised` времени тоже нет, это видно по коду |
| Каким проходом получена точка +5 | **не всегда**: проход +5 длиной 80 с и проход +6 длиной 20 с неразличимы |
| Видел ли человек результат в этот момент | **нет**: действия пользователя не пишутся |

**Оговорка о `seen`.** Это время конца всего прохода по часам биржи, а не ответа по конкретной монете. Данные могли прийти раньше, поэтому `seen` — верхняя граница.

При открытии файла порядок `seen` не проверяется: файл, где +1 получена позже +2, открылся. Поэтому для исхода нужен максимум, а не `seen` одной точки.

## Где уместна отметка

- **У статуса исхода**, если он получен не раньше закрытия следующей свечи, то есть через 60 с и более. Такое же правило уже действует для позднего входа в `entryQuality`.
- **Не ставить** в варианте G: исход узнали вовремя, опоздали только следующие точки.
- **Не ставить** при «Ждём» и «Недостаточно данных»: исхода ещё нет.
- Последовательный, но медленный проход (допустимо до 90 с) тоже получит отметку. Это верно: к тому времени следующая свеча уже закрылась. Но она означает «узнали поздно», а не «был пропуск».

Для будущей проверки решений: исход можно использовать только с момента его получения, а не с закрытия +2. Это касается и обучающих данных.

## Что предлагаю

Формат JSON менять не нужно, старые записи тоже получат отметку. Проверено на временной копии `journal.js`:

```diff
+ function receipt(r,m){
+   const n=m.burst||(r.after.length>=3?3:0);
+   if(!n)return '';
+   const seen=Math.max(...r.after.slice(0,n).map(a=>a.seen)),wait=seen-r.T-n*60000;
+   return 'Исход получен '+stamp(seen)+(wait>=60000?' · задним числом, через '+fmt(wait/60000,1)+' мин после закрытия':'');
+ }
  function plot(r,m){
...
-    '<b>'+status(r,m)+'</b><div class="sub">'+info+'</div></div>'+
+    '<b>'+status(r,m)+'</b><div class="sub">'+receipt(r,m)+'</div><div class="sub">'+info+'</div></div>'+
```

- B, C, E и H теперь отличаются от A на экране и в архиве. G по-прежнему совпадает с A, как и нужно.
- Штатный `test.js`: 50 из 50 до и после правки.
- График и список правка не меняет: в списке отметки не будет, а жёлтую черту стоит подписать «Проверка среза».
- Причину задержки и время разрыва так не узнать. Для них нужны новые поля, например время установки `issue` и время последней попытки. Если добавлять, то вместе с твоим сохранением последнего прохода.

## Проверка в браузере

Chromium, 1440 и 390 px, собранный `Enot-Radar.html`, настоящие хранилище, скачивание и открытие файла. Варианты A–D: скачанный JSON равен хранилищу, архив равен экрану, B и C неотличимы от A. Ошибок страницы и выхода за край нет. С правкой B показывает «задним числом, через 3,0 мин», C — «через 92,0 мин».

## Границы

- Срезы подавались прямо в `historyUI.record`. Сканирование, живой поток, Windows и настоящие устройства не проверялись.
- Из штатных тестов запускался только `test.js`.
- `revised` и одновременная работа двух вкладок не моделировались.
- Выводов о рынке отсюда делать нельзя.
- SCR-008, VPS, торговля, ключи и main не затронуты. Остаток лимита отсюда не виден, признаков расхода от 90% или запроса оплаты не было.

## Повторить

Сохранить как `link30.js` и запустить `node link30.js screener/radar/Enot-Radar.html` на точной версии. Сеть и браузер не нужны.

<details><summary>Тест: все варианты, экран через заглушку</summary>

```js
// node link30.js <Enot-Radar.html>: собранная страница с заглушкой экрана, без сети
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8'),M=60000,T0=1700000040000,P={q:25000,m:3,q5:100000,m5:2,f:.5,h:.35,sp:.05};
function page(){
 const el={},store={},document={hidden:false,addEventListener(){},getElementById:id=>el[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}}};
 const ctx=vm.createContext({document,AbortController,setInterval(){},setTimeout(){},localStorage:{getItem:k=>store[k]??null,setItem:(k,v)=>{store[k]=v}}});
 for(const [,s] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))vm.runInContext(s,ctx);
 return {el,...vm.runInContext('({R:Radar,H:RadarHistory,U:historyUI})',ctx)};
}
let z=7;const rnd=()=>(z=(z*1103515245+12345)%2**31)/2**30-1;for(let i=0;i<20;i++)rnd();
const walk=(p,s)=>{const o=[p];for(let i=1;i<200;i++)o.push(+(o[i-1]*(1+s*rnd())).toFixed(8));return o};
const btc=walk(100000,.001),alt=walk(10,.002);                        // индекс 94 = минута 0
const V={burst:[16000,18000,12000,60000,40000,40000,40000],calm:[16000,18000,12000,10000,10000,10000,10000]};
const vols=k=>Array.from({length:200},(_,i)=>V[k][i-93]??10000);
const cut=(R,c,v,d)=>{const T=T0+d*M;return R.series(c.slice(d,d+95).map((x,i)=>{const t=T+(i-95)*M;return[t,0,0,0,String(x),'1',t+M-1,String(v[d+i])]}),T)};
const clock=t=>{const s=Math.round((t-T0)/1000);return '+'+Math.floor(s/60)+':'+String(s%60).padStart(2,'0')};
const text=h=>h.replace(/<title>.*?<\/title>/g,'').replace(/<[^>]+>/g,' ').replace(/\s+/g,' ');
function look(g){
 const h=g.el.eventInfo.innerHTML,n=[...h.matchAll(/<polyline[^>]*points="([^"]*)"/g)].at(-1)[1].split(' ').length-16;
 return {status:h.match(/<b>(.*?)<\/b>/)[1],points:n,yellow:h.match(/M([\d.]+) 5V178" stroke="#ffc36c"/)[1],svg:h.match(/<svg[\s\S]*<\/svg>/)[0],text:text(h),list:text(g.el.events.innerHTML)};
}
// шаг: минута прохода; -минута = проход был, монеты нет в ответе; [минута, секунды] = другая длительность
function play(steps,kind='burst'){
 const g=page(),v=vols(kind),log=[];
 for(const s of steps){
  const [x,sec]=Array.isArray(s)?s:[s,3],d=Math.abs(x),T=T0+d*M,b=cut(g.R,btc,vols('calm').fill(10000),d),a=x<0?null:cut(g.R,alt,v,d);
  const data=d?[]:[{...g.R.analyze(a,b,P),symbol:'AAAUSDT',spread:.02,ok:true}];   // после 0 новых эпизодов нет, follow работает
  g.U.record({T,now:T+sec*1000,btc:b,res:a?[['AAAUSDT',a]]:[]},data,P,false,true);
  const l=look(g);log.push({at:clock(T+sec*1000),status:l.status,points:l.points,yellow:l.yellow,n:g.U.journal.rows.length});
 }
 const json=g.U.journal.json(),r=JSON.parse(json).rows[0];
 return {json,r,log,live:look(g),g};
}
// что можно вывести из одного JSON
function known(r,H){
 const m=H.facts(r),i=m.burst||(r.after.length>=3?3:0);
 if(!i)return null;
 const seen=Math.max(...r.after.slice(0,i).map(a=>a.seen)),close=r.T+i*M;
 return {i,seen,close,late:seen>=close+M};
}
async function archive(json){
 const g=page();await g.el.logFile.onchange({target:{files:[{size:json.length,text:async()=>json}],value:''}});return look(g);
}
const skip=(a,b)=>Array.from({length:b-a+1},(_,i)=>-(a+i));
const cases={
 'A подряд 0…+5':[0,1,2,3,4,5],
 'B монеты нет до +5':[0,...skip(1,4),5],
 'B2 проходов нет до +5':[0,5],
 'C только +94':[0,...skip(1,93),94],
 'D только +95':[0,...skip(1,94),95],
 'E +1, затем +95':[0,1,...skip(2,94),95],
 'F +1, затем +96':[0,1,...skip(2,95),96],
 'G 0…+2, затем +5':[0,1,2,...skip(3,4),5],
 'H 0,+1, затем +3':[0,1,-2,3,4,5]};
(async()=>{
 const out={};
 for(const [name,steps] of Object.entries(cases)){
  const x=out[name]=play(steps),k=known(x.r,x.g.H),a=await archive(x.json);x.arch=a;
  assert.equal(x.log.every(l=>l.n===1),true);
  console.log('\n'+name,'\n  точки (закрытие→получение):',x.r.after.map((p,i)=>clock(T0+(i+1)*M)+'→'+clock(p.seen)).join('  ')||'нет','| issue',JSON.stringify(x.r.issue));
  console.log('  исход известен:',k?clock(k.seen)+(k.late?' ПОЗДНО на '+(k.seen-k.close)/1000+' с':' вовремя'):'никогда');
  let prev='';for(const l of x.log){const s=l.status+' | точек '+l.points+' | жёлтая x='+l.yellow;if(s!==prev)console.log('  экран',l.at,s);prev=s}
  console.log('  архив:',a.status,'| точек',a.points,'| карточка как при получении:',a.text===x.live.text&&a.svg===x.live.svg);
 }
 const A=out['A подряд 0…+5'],same=n=>out[n].arch.text===A.arch.text&&out[n].arch.svg===A.arch.svg&&out[n].arch.list===A.arch.list;
 console.log('\nАрхив неотличим от A (список, карточка, график):',Object.keys(cases).filter(n=>n[0]!=='A'&&same(n)).join('; ')||'нет');
 const strip=j=>JSON.stringify(JSON.parse(j,(k,v)=>Array.isArray(v)&&k==='after'?v.map(({seen,...o})=>o):v));
 console.log('JSON A и B равны:',A.json===out['B монеты нет до +5'].json,'; без after[].seen равны:',strip(A.json)===strip(out['B монеты нет до +5'].json));
 console.log('Причина задержки. JSON B и B2 побайтно равны:',out['B монеты нет до +5'].json===out['B2 проходов нет до +5'].json);
 console.log('Ожидание. JSON сразу после 0 и после пустых +1…+4 равны:',play([0]).json===play([0,...skip(1,4)]).json);
 console.log('Разрыв. JSON при возврате на +95 и +100 равны:',play([0,95]).json===play([0,100]).json&&play([0,95]).json===play([0,...skip(1,94),95]).json);
 const c=play([0,1,2,3,4,5],'calm'),d=play([0,5],'calm');
 console.log('Без всплеска:',c.live.status,'| подряд',clock(known(c.r,c.g.H).seen),'| поздно',clock(known(d.r,d.g.H).seen),'| экран одинаков',c.live.text===d.live.text&&c.live.svg===d.live.svg);
 const s5=play([0,[5,80]]).json,s6=play([0,[6,20]]).json;
 console.log('Минута прохода. +5 через 80 с и +6 через 20 с, JSON равны:',s5===s6);
 const bad=JSON.parse(A.json);bad.rows[0].after[0].seen=T0+600*M;let ok=true;try{A.g.H.make(JSON.stringify(bad))}catch{ok=false}
 console.log('Порядок seen не проверяется (файл с +1 позже +2 открыт):',ok);
 // медленный, но последовательный проход
 const w=play([0,1,[2,80]]);console.log('Проход +2 длиной 80 с:',JSON.stringify({...known(w.r,w.g.H),seen:clock(w.r.after[1].seen),close:'+2:00'}));
})();
```

</details>

<details><summary>Проверка экрана: node ui30.js screener/radar/Enot-Radar.html (нужен Playwright)</summary>

```js
// node ui30.js <Enot-Radar.html>: Chromium, настоящие хранилище, скачивание и открытие архива
const {chromium}=require('playwright'),fs=require('fs'),file='file://'+require('path').resolve(process.argv[2]);
const inject=d=>{const M=60000,T0=1700000040000;let z=7;const rnd=()=>(z=(z*1103515245+12345)%2**31)/2**30-1;for(let i=0;i<20;i++)rnd();
 const walk=(p,s)=>{const o=[p];for(let i=1;i<200;i++)o.push(+(o[i-1]*(1+s*rnd())).toFixed(8));return o};
 const btc=walk(100000,.001),alt=walk(10,.002),v=Array.from({length:200},(_,i)=>[16000,18000,12000,60000,40000,40000,40000][i-93]??10000),T=T0+d*M;
 const cut=(c,v)=>Radar.series(c.slice(d,d+95).map((x,i)=>{const t=T+(i-95)*M;return[t,0,0,0,String(x),'1',t+M-1,String(v[d+i])]}),T);
 const P={q:25000,m:3,q5:100000,m5:2,f:.5,h:.35,sp:.05},a=cut(alt,v),b=cut(btc,v.map(()=>10000));
 historyUI.record({T,now:T+3000,btc:b,res:[['AAAUSDT',a]]},d?[]:[{...Radar.analyze(a,b,P),symbol:'AAAUSDT',spread:.02,ok:true}],P,false,true)};
const open=()=>document.getElementById('logBox').open=true;
const look=()=>({card:document.getElementById('eventInfo').innerText.replace(/\s+/g,' '),svg:document.querySelector('#eventInfo svg').outerHTML,over:document.documentElement.scrollWidth>innerWidth});
(async()=>{const b=await chromium.launch();
 for(const width of [1440,390]){const got={};
  for(const [n,steps] of [['A подряд',[0,1,2,3,4,5]],['B +5',[0,5]],['C +94',[0,94]],['D +95',[0,95]]]){
   const c=await b.newContext({viewport:{width,height:900}}),p=await c.newPage(),err=[];p.on('pageerror',e=>err.push(e.message));
   await p.route(/^https?:|^wss?:/,r=>r.abort());await p.goto(file);await p.evaluate(open);
   for(const d of steps)await p.evaluate(inject,d);
   const live=await p.evaluate(look),store=await p.evaluate(()=>localStorage.getItem('enot-radar-history-1'));
   const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#jsonLog')]);const json=fs.readFileSync(await dl.path(),'utf8');
   const c2=await b.newContext({viewport:{width,height:900}}),q=await c2.newPage();await q.goto(file);await q.evaluate(open);
   await q.setInputFiles('#logFile',{name:'a.json',mimeType:'application/json',buffer:Buffer.from(json)});await q.waitForSelector('#eventInfo svg');
   const arch=await q.evaluate(look);got[n]=arch;
   if(process.argv[3]&&n==='B +5')await q.locator('#eventInfo').screenshot({path:process.argv[3]+width+'.png'});
   console.log(width,n,'| файл = хранилище',json===store,'| архив = экран',JSON.stringify(arch)===JSON.stringify(live),'| архив = A',arch.card===got['A подряд'].card&&arch.svg===got['A подряд'].svg,'| ошибок',err.length,'| выход за край',arch.over,'|',arch.card.match(/(Всплеск|Недостаточно).*?(собраны|неполное)\./)?.[0]);
   await c.close();await c2.close()}}
 await b.close()})();
```

</details>
