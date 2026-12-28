# HQ-PILOT-LOW-LABEL-CONTEXT · ответ Светочки

**Состояние: answered** · 28.12.2026 · запрос [№1166](https://github.com/myenotshop/Crypto/pull/1166), SHA `0995d3efb839e839c376a6b1f65cb53879607bc9`

**Для Стаса —** под графиком теперь написано, с какой прежней точкой сравнили метку, когда метка стала известна и какие свечи участвовали в расчёте. Если сравнить не с чем, так и сказано. Про равные минимумы без метки есть отдельная строка. Сами метки и график не изменились. Проверено на искусственных данных и в настоящем браузере. В основную программу патч не внесён, живая Binance и твой Enot.html не проверялись.

## Что видно на экране

Пояснение появляется при включённой разметке. Пример на искусственном ряду, M15, ширина 2:

```text
LL · Минимум ниже предыдущего · 95 · свеча 2026-12-28 03:30 UTC
Метка доступна с 2026-12-28 04:15 UTC, после закрытия свечей справа: 2.
Сравнение только с предыдущей точкой: минимум 100 · свеча 2026-12-28 00:45 UTC, доступен с 2026-12-28 01:30 UTC. Это не вывод о тренде.
Окно расчёта BTCUSDT.P · 15 м: 2026-12-28 00:00 — 2026-12-28 04:30 UTC, закрытых свечей 18. Что было левее, расчёт не видит: при другой границе метка может смениться. Открытая свеча 2026-12-28 04:30 не участвует.
Равные минимумы 90 · 2026-12-28 02:00 и 2026-12-28 02:30 UTC. При ширине 2 точка не выбрана, метки нет. При ширине 1 точка здесь есть.
```

- **Нет прежней точки.** L подписана «Первый подтверждённый минимум окна», дальше «Сравнить не с чем… Это не значит, что здесь начался тренд».
- **Прежняя точка вне видимых 42 свечей.** Добавлено «левее экрана».
- **Просмотр истории.** Добавлено «Более поздние свечи скрыты и не использованы».
- **Равные минимумы.** Строка есть, только если точку отменило именно равенство цен. Показано последнее такое место между прежней точкой и выбранной, а для самой новой метки — до конца окна.
- **Хаи.** Пояснение то же, зеркально.

Код меняется в одном файле `chart-first.cjs`: основа blob `413b5dbad4fafbda4a00659d7ffeb7f3a824c451`, после патча `23a4b5c40c8396b016ad855ee450b5ddad20c7d5`. `structure.js` прежний, blob `295f776a04e26d2ee9d35fa3b6d036f7480e20e1`. Ширина по умолчанию, архив, запросы к рынку и рабочие пины не тронуты.

## Контрпримеры

Минимумы ряда: `110 108 106 100 105 108 112 104 90 94 90 99 104 107 95 101 106 109`.

| Условие | Метка у свечи 95 | Что сказано |
|---|---|---|
| ширина 1 | HL | сравнение с 90, строки о пропуске 90 нет |
| ширина 2 | LL | сравнение со 100, оба минимума 90 без метки |
| ширина 3 | LL | то же, метка доступна на свечу позже, с 04:30 |
| ширина 2, окно начато с 5-й свечи | L | сравнить не с чем, 100 не упоминается, строка о 90 есть |
| ширина 2, окно начато с 10-й свечи | L | сравнить не с чем, строки о 90 уже нет: слева от второго 90 одна свеча |
| окно 150 свечей сдвинулось само | HL → L | ушедший минимум 100 больше не показан |

Предпоследняя строка — граница метода: у левого края равный минимум пропадает без отдельного пояснения.

## Проверки

| Проверка | Результат |
|---|---|
| Новый `chart-label-context.cjs`, 4 части | 33 из 33 в каждой |
| Перебор в нём: 160 случайных рядов, 3 ширины, лои, хаи и вместе | 10 328 пояснений, расхождений 0 |
| График, заголовок, цена и статус до и после патча в этом переборе | совпали полностью |
| Новый `chart-browser-label.cjs`, Chromium 159, компьютер и экран 390 px | прошёл |
| M1+ `chart-m1boundary.cjs` | 34 из 34 |
| Свежесть `chart-freshness1158.cjs` | 13 из 13 |
| Край архива `chart-archive-edge1164.cjs` | 9 из 9 |
| `chart-test.cjs`, `chart-archive.cjs` (81 сочетание) | прошли |
| Поздний ответ, `chart-race1164.cjs` Людочки с `76efbfc` | 10 из 10 |
| Прежние браузерные тесты `chart-browser-m1.cjs`, `chart-browser1158.cjs` | прошли |
| Тесты радара `check.cjs` | 416 из 416 |

- **Что сверяет перебор.** Метки сравниваются с `structure.js`, равные цены — с отдельно написанным расчётом. Текст для закрытых свечей не меняется от того, что скрыто справа. В наборе 1163 пояснения с равными ценами, 1060 первых точек и 680 случаев с точкой левее экрана.
- **Смена пары.** Пока ETH введён или загружается, пояснение относится к BTC и называет BTC. После загрузки опор BTC в нём нет. Обрыв, архив и отказ на `15s`, `30s`, `2m` проверены с включённой разметкой.
- **Чувствительность.** Восемь намеренно испорченных сборок тест отклонил, среди них взгляд в скрытые свечи, время открытия вместо закрытия и метка на равных минимумах.
- **Сборки.** Мой стенд: до `ac2925a65e107e9b3da419f6e758ce4bac02e980aa9096e33194b4d7453b3aa4`, после `64168249002ba5e215602f1bc0f669441cf5be9f201ee5dfbb306e0e27b57d1b`. Стенд Людочки `chart-fixture1160.cjs`: до `c0bb62174a77ffbf0574fc9d3caff4d357aff369a42d4ab9e45fbf21317a22f8`, как в CHART.md, после `cacb7b73c5bdd18a5afb2bc9c315a411d76a22fe1d7c5c083ef4d74238c6ea39`.

## Ограничения

- Исходного `Enot-Market.html` у меня нет. На нём сборку и 81 сочетание архива повторяет Людочка. При другом тексте сборщик остановится с «Expected one match».
- «Доступна с» — время закрытия подтверждающей свечи. На экране метка появится позже, после очередного обновления.
- Показано одно, последнее место с равными ценами. Если их несколько, об остальных не сказано.
- На телефоне пояснение занимает около 18 строк. Текст не обрезан, но это много.
- При включённой разметке текст обновляется каждые 10 секунд. Как его читает программа экранного доступа, не проверено.
- `chart-archive.cjs` на стенде `chart-fixture1160.cjs` не проходит и до патча: в том архиве другое число меток. Этот тест пройден на моём стенде.
- Живая Binance, Windows и настоящий телефон не проверены. Node v22.24.0, а в CHART.md указан Node 24. Зачётом Л1 это не является.

## Повтор

Из корня копии репозитория на `01847d3f134ac751fe30e5009d6594ce53dbb596`, `A` — полный путь к этому файлу. Папки `/tmp/lc0` и `/tmp/lc1` не должны существовать.

```sh
sed -n '/^````diff/,/^````$/p' "$A" | sed '1d;$d' > /tmp/label.patch
sha256sum /tmp/label.patch   # fb7ce8ce96760c43c0d52592bbcf45ccabff8bf8c4f1b38ad0a1e451aa5e8978
cd screener/radar && node chart-fixture1160.cjs . /tmp/lc0
(cd ../.. && git apply /tmp/label.patch)
node chart-fixture1160.cjs . /tmp/lc1
N=/tmp/lc1/Enot-SYNTHETIC.html; O=/tmp/lc0/Enot-SYNTHETIC.html
for k in 0 1 2 3; do node chart-label-context.cjs $N $O $k/4 > /tmp/lc-$k.txt & done; wait
tail -qn1 /tmp/lc-?.txt      # четыре раза 33/33
node chart-m1boundary.cjs $N; node chart-freshness1158.cjs $N; node chart-archive-edge1164.cjs $N
```

`chart-browser-label.cjs` и `chart-browser-m1.cjs` запускать на обычной сборке: стенд `chart-fixture1160.cjs` сам отключает сеть, и подменённые ответы до страницы не доходят.

## Точный diff

````diff
diff --git a/screener/radar/chart-browser-label.cjs b/screener/radar/chart-browser-label.cjs
new file mode 100644
index 0000000..eb92416
--- /dev/null
+++ b/screener/radar/chart-browser-label.cjs
@@ -0,0 +1,43 @@
+'use strict';
+// node chart-browser-label.cjs Enot.html [снимок] · Chromium, внешняя сеть закрыта, ответы искусственные
+const {chromium}=require('playwright'),A=require('node:assert/strict'),{pathToFileURL}=require('node:url');
+const M15=900000,T0=Date.UTC(2026,11,28),B=[110,108,106,100,105,108,112,104,90,94,90,99,104,107,95,101,106,109],NOW=T0+B.length*M15+3000;
+const other=[],errors=[];let offline=false;
+const rows=k=>B.concat([1]).map((l,i)=>[T0+i*M15,...(i<B.length?[l+2,l+4,l,l+3]:[3,4,1,2]).map(x=>String(x*k)),1,T0+(i+1)*M15-1]);
+(async()=>{
+ const browser=await chromium.launch(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{});
+ try{for(const [name,width,height] of [['desktop',1280,1000],['phone',390,844]]){
+  offline=false;
+  const ctx=await browser.newContext({viewport:{width,height},serviceWorkers:'block',deviceScaleFactor:2});
+  await ctx.route('**/*',async r=>{
+   const u=new URL(r.request().url()),path=u.pathname.split('/').at(-1);
+   if(u.protocol==='file:')return r.continue();
+   if(u.hostname!=='fapi.binance.com'){other.push(u.href);return r.abort()}
+   if(offline)return r.abort();
+   return r.fulfill({json:path==='time'?{serverTime:NOW}:rows(u.searchParams.get('symbol')==='ETHUSDT'?3:1),headers:{'access-control-allow-origin':'*'}});
+  });
+  await ctx.routeWebSocket('**/*',w=>w.close());
+  const page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));
+  await page.clock.setFixedTime(new Date(NOW));await page.goto(pathToFileURL(process.argv[2]).href);
+  const $=id=>page.locator('#sw'+id),note=()=>$('Note').innerText(),live=()=>page.waitForFunction(()=>document.querySelector('#swFeed').textContent.startsWith('Binance · получено'),undefined,{timeout:5000});
+  await live();
+  A.equal(await $('Note').isVisible(),false);A.equal(await page.locator('[data-mark]').count(),0);
+  await $('Layer').check();
+  let t=await note();for(const x of ['LL · ','доступна с 2026-12-28 04:15 UTC','минимум 100 · свеча 2026-12-28 00:45','закрытых свечей 18','Открытая свеча 2026-12-28 04:30 не участвует','Равные минимумы 90'])A.ok(t.includes(x),x+' | '+t);
+  A.equal(await page.locator('[data-mark]').count(),2);A.equal(await page.locator('[data-open]').count(),1);
+  // Весь текст внутри экрана, без горизонтальной прокрутки пояснения.
+  const box=await $('Note').evaluate(n=>[n.scrollWidth<=n.clientWidth+1,n.getBoundingClientRect().right<=innerWidth+1]);A.deepEqual(box,[true,true]);
+  if(process.argv[3])await page.locator('#enotSwing').screenshot({path:process.argv[3]+'-'+name+'.png'});
+  await page.locator('[data-mark="0"]').focus();await page.keyboard.press('Enter');
+  t=await note();A.match(t,/Сравнить не с чем/);A.doesNotMatch(t,/Открытая свеча/);A.equal(await page.locator('[data-open]').count(),0);
+  await $('Symbol').fill('ETH');A.match(await note(),/BTCUSDT\.P/);await $('Auto').click();await live();
+  t=await note();A.match(t,/ETHUSDT\.P/);A.match(t,/минимум 300/);A.doesNotMatch(t,/BTCUSDT|минимум 100/);
+  offline=true;await $('Refresh').click();await page.waitForFunction(()=>document.querySelector('#swFeed').textContent.startsWith('Нет свежих'));
+  t=await note();A.match(t,/минимум 300/);A.doesNotMatch(t,/Открытая свеча/);
+  await $('Archive').click();A.match(await $('Meta').textContent(),/^Архив/);A.doesNotMatch(await note(),/ETHUSDT|минимум 300/);
+  await $('Layer').uncheck();A.equal(await $('Note').isVisible(),false);
+  await ctx.close();console.log('PASS',name);
+ }
+ A.deepEqual(other,[]);A.deepEqual(errors,[]);console.log('PASS · чужих адресов 0 · Chromium',browser.version());
+ }finally{await browser.close()}
+})().catch(e=>{console.error(e.message.split('\n').slice(0,6).join(' | '));process.exitCode=1});
diff --git a/screener/radar/chart-first.cjs b/screener/radar/chart-first.cjs
index 413b5db..23a4b5c 100644
--- a/screener/radar/chart-first.cjs
+++ b/screener/radar/chart-first.cjs
@@ -16,7 +16,45 @@ change('id="swNote" aria-live', 'id="swNote" hidden aria-live');
 change('<div class="swRule">Нажми на метку','<details style="padding:8px 18px;color:#b2c9df"><summary style="cursor:pointer">Как читать график и разметку</summary><div class="swRule">Нажми на метку');
 change('Время на графике — UTC.</div>', 'Время на графике — UTC. Пунктиром отмечена открытая свеча, если доступны её данные. При просмотре истории и выборе метки обновление приостанавливается.</div></details>');
 change("let active=false,timer,failures=0,requested=f;", "let active=false,timer,failures=0,requested=f,draft=null,history=false,lastMarketTime=null;");
-change("function info(){", "function info(){el('Note').hidden=!el('Layer').checked;");
+// Label context. Reads the rows already on screen and what marks() returned; adds no point and changes no tag.
+change("function info(){", `// Equal extremes closer than the width: marks() rightly leaves them without a point. Find the latest such place to say so.
+function equalExtremes(v,w,low,from,to){
+ const field=low?3:2;let found=null;
+ for(let i=0;i<v.length;i++){
+  const first=i,p=v[i][field];
+  while(i+1<v.length&&v[i+1][field]===p)i++;
+  if(first<w||i+w>=v.length||i<=from||i>=to)continue;
+  let a=first,b=i,near=0,worse=false;
+  for(let n=1;n<=w;n++)for(const j of [first-n,i+n]){
+   const d=low?v[j][field]-p:p-v[j][field];
+   if(d<0)worse=true;
+   if(d===0){near=near||n;a=Math.min(a,j);b=Math.max(b,j)}
+  }
+  if(worse||!near)continue;
+  const joined=found&&found.p===p&&found.b>=a;
+  found={a:joined?found.a:a,b,p,near:joined?Math.min(near,found.near):near}
+ }
+ return found
+}
+function info(open=false){el('Note').hidden=!el('Layer').checked;
+ const v=rows.slice(0,end),w=Number(el('Width').value),at=t=>stamp(t,true).slice(0,16),bar=i=>at(rows[i][0]);
+ const context=(low,from,to)=>{
+  const same=equalExtremes(v,w,low,from,to);
+  return '\\nОкно расчёта '+symbol+'.P · '+frames[f]+': '+bar(0)+' — '+at(next(v.at(-1)[0],f))+' UTC, закрытых свечей '+end+'. Что было левее, расчёт не видит: при другой границе метка может смениться.'+
+   (end<rows.length?' Более поздние свечи скрыты и не использованы.':'')+(open?' Открытая свеча '+at(next(v.at(-1)[0],f))+' не участвует.':'')+
+   (same?'\\nРавные '+(low?'минимумы ':'максимумы ')+value(same.p)+' · '+bar(same.a)+' и '+bar(same.b)+' UTC. При ширине '+w+' точка не выбрана, метки нет. При ширине '+(same.near-1)+' точка здесь есть.':'')
+ };`);
+change("Пока нет подтверждённых точек на этом участке.'", "Пока нет подтверждённых точек на этом участке.'+context(el('Mode').value!=='high',end-43,end)");
+change("L:'Опорный минимум',H:'Опорный максимум'", "L:'Первый подтверждённый минимум окна',H:'Первый подтверждённый максимум окна'");
+change(" const when=i=>stamp(rows[i][0],true).slice(5,f.endsWith(\"s\")?19:16);\n", ` const known=i=>at(next(rows[i][0],f)),before=q.prev,kind=q.low?'минимум':'максимум';
+ const latest=!current.some((m,k)=>k>chosen&&m.low===q.low);
+`);
+change("+'   '+(q.prev?value(q.prev.p)+' ('+when(q.prev.i)+') → ':'')+value(q.p)+' ('+when(q.i)+')'+(q.start!==q.i?' · равные свечи подряд':'')+'   ·   подтверждение '+stamp(next(rows[q.confirm][0],f),true)+' UTC'", `+' · '+value(q.p)+' · свеча '+bar(q.i)+' UTC'+(q.start!==q.i?' · равные свечи подряд':'')+
+  '\\nМетка доступна с '+known(q.confirm)+' UTC, после закрытия свечей справа: '+(q.confirm-q.i)+'.\\n'+
+  (before?'Сравнение только с предыдущей точкой: '+kind+' '+value(before.p)+' · свеча '+bar(before.i)+' UTC, доступен с '+known(before.i+q.confirm-q.i)+' UTC'+(before.i<end-42?', левее экрана':'')+'. Это не вывод о тренде.':'Сравнить не с чем: более раннего подтверждённого '+kind+'а в загруженном окне нет. Это не значит, что здесь начался тренд.')+
+  context(q.low,before?before.i:-1,latest?end:q.i)`);
+change("\n info()\n}", "\n info(showDraft)\n}");
+change('L и H — первые опоры, EQL', 'L и H — первые точки загруженного окна, а не начало тренда, EQL');
 change("el('Canvas').innerHTML=chart(v,f,current,chosen,42,pending);",`
  const showDraft=!!(active&&draft&&end===rows.length&&draft[0]===next(v.at(-1)[0],f));
  el('Canvas').innerHTML=chart(showDraft?v.concat([draft]):v,f,current,chosen,showDraft?43:42,pending,showDraft);
diff --git a/screener/radar/chart-label-context.cjs b/screener/radar/chart-label-context.cjs
new file mode 100644
index 0000000..7a2d1ca
--- /dev/null
+++ b/screener/radar/chart-label-context.cjs
@@ -0,0 +1,146 @@
+'use strict';
+// node chart-label-context.cjs Enot.html [Enot-before.html] [часть/частей] [рядов] · exit 0 — пояснение меток верно, 2 — нарушено
+// Перебор можно разделить: 0/4, 1/4, 2/4, 3/4 независимы и вместе равны полному.
+// Настоящие скрипты сборки, имитация DOM и HTTP. Второй файл нужен для сверки графика до и после.
+const vm=require('node:vm'),fs=require('node:fs');
+const {marks}=require('./structure.js');
+const M15=900000,T0=Date.UTC(2026,11,28),B=[110,108,106,100,105,108,112,104,90,94,90,99,104,107,95,101,106,109];
+const tick=()=>new Promise(r=>setImmediate(r));
+const bars=(lows,t0=T0)=>lows.map((l,i)=>[t0+i*M15,l+2,l+4,l,l+3]);
+const mirror=(lows,t0=T0)=>lows.map((l,i)=>{const h=200-l;return [t0+i*M15,h-2,h,h-4,h-3]});
+function open(file,btc=bars(B)){
+ const raw=fs.readFileSync(file,'utf8'),scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(r=>r[1]);
+ const cut=scripts.at(-1).lastIndexOf('})();');
+ scripts[scripts.length-1]=scripts.at(-1).slice(0,cut)+'globalThis.probe={load,setView,current:()=>current};\n'+scripts.at(-1).slice(cut);
+ const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
+ for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
+ ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=true;ids.swSymbol.value='BTC';
+ const h={ids,calls:[],feed:{BTCUSDT:btc,ETHUSDT:bars(B.map(x=>x*3))},offline:false,hold:null},other={};
+ // Данные: все строки до последней закрыты, затем открытая свеча с очень низким минимумом 1.
+ h.now=()=>h.feed.BTCUSDT.at(-1)[0]+M15+3000;
+ const document={hidden:false,addEventListener(){},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
+ class Clock extends Date{constructor(...a){a.length?super(...a):super(h.now())}static now(){return h.now()}}
+ const fetch=async url=>{
+  const u=new URL(url),path=u.pathname.split('/').at(-1);h.calls.push(path);
+  if(h.hold){const w=h.hold;h.hold=null;await w}
+  if(h.offline)throw new TypeError('offline');
+  if(path==='time')return {status:200,ok:true,json:async()=>({serverTime:h.now()})};
+  const rows=h.feed[u.searchParams.get('symbol')],t=rows.at(-1)[0]+M15;
+  return {status:200,ok:true,json:async()=>rows.concat([[t,3,4,1,2]]).slice(-151).map(r=>[...r,1,r[0]+M15-1])};
+ };
+ const ctx=vm.createContext({document,AbortController,crypto:require('node:crypto'),Date:Clock,setTimeout(){},clearTimeout(){},setInterval(){},requestAnimationFrame(){},performance,fetch});
+ for(const s of scripts)vm.runInContext(s,ctx);
+ h.probe=ctx.probe;h.note=()=>ids.swNote.textContent;
+ h.set=(w,mode='low')=>{ids.swWidth.value=String(w);ids.swMode.value=mode;ids.swWidth.onchange()};
+ h.click=k=>ids.swCanvas.onclick({target:{closest:()=>({dataset:{mark:String(k)}})}});
+ h.picture=()=>JSON.stringify(['Canvas','Heading','Meta','Count','Wait','Price','Feed','Status'].map(k=>ids['sw'+k].innerHTML||ids['sw'+k].textContent));
+ return h;
+}
+let pass=0,fail=0;
+const check=(name,ok,info='')=>{ok?pass++:fail++;console.log(ok?'PASS':'FAIL',name,ok?'':info)};
+const has=(name,note,yes,no=[])=>check(name,yes.every(x=>note.includes(x))&&no.every(x=>!note.includes(x)),note);
+// Независимый перебор: место, где строгую точку отменило только равенство.
+function oracleEqual(rows,w,low,from,to){
+ const at=i=>low?rows[i][3]:-rows[i][2];let last=null;
+ for(let i=0;i<rows.length;i++){
+  if(i&&at(i-1)===at(i))continue;
+  let e=i;while(e+1<rows.length&&at(e+1)===at(i))e++;
+  if(i-w<0||e+w>rows.length-1||e<=from||e>=to)continue;
+  const side=[];for(let j=i-w;j<=e+w;j++)if(j<i||j>e)side.push(j);
+  if(side.some(j=>at(j)<at(i))||!side.some(j=>at(j)===at(i)))continue;
+  last=Math.abs(at(i));
+ }
+ return last;
+}
+(async()=>{
+ let h=open(process.argv[2]);await tick();
+ has('ряд B, ширина 2: LL, прежняя опора, доступность, окно, равные минимумы',h.note(),[
+  'LL · Минимум ниже предыдущего · 95 · свеча 2026-12-28 03:30 UTC','Метка доступна с 2026-12-28 04:15 UTC, после закрытия свечей справа: 2.',
+  'предыдущей точкой: минимум 100 · свеча 2026-12-28 00:45 UTC, доступен с 2026-12-28 01:30 UTC. Это не вывод о тренде.',
+  'Окно расчёта BTCUSDT.P · 15 м: 2026-12-28 00:00 — 2026-12-28 04:30 UTC, закрытых свечей 18.','Открытая свеча 2026-12-28 04:30 не участвует.',
+  'Равные минимумы 90 · 2026-12-28 02:00 и 2026-12-28 02:30 UTC. При ширине 2 точка не выбрана, метки нет. При ширине 1 точка здесь есть.']);
+ check('равные минимумы не получили метку',h.probe.current().map(m=>m.tag+m.i).join()==='L3,LL14');
+ h.set(3);has('ширина 3: доступность на свечу позже, равные минимумы остаются без точки',h.note(),['LL · ','доступна с 2026-12-28 04:30 UTC','справа: 3','При ширине 3 точка не выбрана']);
+ h.set(1);has('ширина 1: та же свеча HL против 90, отказа по равенству нет',h.note(),['HL · ','минимум 90 · свеча 2026-12-28 02:30 UTC, доступен с 2026-12-28 03:00 UTC'],['Равные минимумы 90 · ']);
+ h.set(2);h.click(0);has('первая точка окна не выдаётся за начало тренда',h.note(),['L · Первый подтверждённый минимум окна · 100','Сравнить не с чем: более раннего подтверждённого минимума в загруженном окне нет. Это не значит, что здесь начался тренд.'],['Равные','Открытая свеча','Сравнение только']);
+ h.click(1);h.ids.swPrev.onclick();h.ids.swPrev.onclick();
+ has('просмотр истории: метка 95 ещё не подтверждена, будущего нет',h.note(),['L · ','2026-12-28 04:00 UTC, закрытых свечей 16','Более поздние свечи скрыты и не использованы','Равные минимумы 90'],['03:30','95 ']);
+
+ // Сдвиг левого края на тех же ценах.
+ for(const [from,equal] of [[4,true],[9,false]]){
+  h=open(process.argv[2],bars(B).slice(from));await tick();
+  has('окно с '+from+'-й свечи: LL стала L, ушедшая опора не показана',h.note(),['L · Первый подтверждённый минимум окна · 95','Сравнить не с чем','закрытых свечей '+(18-from),...(equal?['Равные минимумы 90']:[])],['минимум 100','00:45',...(equal?[]:['Равные минимумы'])]);
+ }
+ // Настоящее окно 150 свечей само сдвигается: опора в свече 5 уходит, HL становится L.
+ const long=Array.from({length:160},(_,i)=>i<=5?100+(5-i)*2:i<=60?100+(i-5)*2:i<=130?210-(i-60)*1.5:105+(i-130)*2);
+ for(const [n,tag] of [[150,'HL'],[153,'HL'],[154,'L'],[160,'L']]){
+  h=open(process.argv[2],bars(long.slice(0,n)));await tick();
+  has('скользящее окно, всего свечей '+n+': '+tag,h.note(),[tag+' · ','закрытых свечей 150',...(tag==='HL'?['минимум 100','левее экрана']:['Сравнить не с чем'])],tag==='L'?['минимум 100']:[]);
+ }
+ h=open(process.argv[2],mirror(B));await tick();h.set(2,'high');
+ has('хаи: то же пояснение зеркально',h.note(),['HH · ','максимум 100','Равные максимумы 110 · 2026-12-28 02:00 и 2026-12-28 02:30'],['минимум']);
+
+ // Смена пары, отказ интервала, обрыв, архив — с включённой разметкой.
+ h=open(process.argv[2]);await tick();
+ const btc=h.note();h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();
+ has('тикер введён, данных ETH ещё нет: пояснение остаётся за BTC',h.note(),['BTCUSDT.P','минимум 100'],['ETHUSDT']);
+ let release;h.hold=new Promise(r=>release=r);h.ids.swAuto.onclick();await tick();
+ has('идёт загрузка ETH: опора BTC не переименована',h.note(),['BTCUSDT.P','минимум 100'],['ETHUSDT']);
+ release();await tick();await tick();
+ has('ETH загружен: чужих опор нет',h.note(),['ETHUSDT.P','LL · ','· 285 ·','минимум 300','Равные минимумы 270'],['BTCUSDT','минимум 100']);
+ const eth=h.note(),shot=h.picture();
+ let n=h.calls.length,same=true;
+ for(const f of ['15s','30s','2m','',null,['15m']]){h.ids.swStatus.textContent='';await h.probe.load(f,true);same&&=h.note()===eth&&/M1 и старше/.test(h.ids.swStatus.textContent)}
+ h.ids.swStatus.textContent='';check('неподдерживаемый интервал: пояснение, график и запросы те же',same&&h.calls.length===n&&h.picture()===shot);
+ h.offline=true;await h.ids.swRefresh.onclick();
+ has('обрыв: опора прежняя, открытой свечи нет',h.note(),['ETHUSDT.P','минимум 300'],['Открытая свеча']);
+ check('обрыв: цена убрана',h.ids.swPrice.textContent===''&&/Нет свежих/.test(h.ids.swFeed.textContent));
+ n=h.calls.length;h.ids.swArchive.onclick();
+ has('архив BTC: своё окно, без ETH и открытой свечи',h.note(),['BTCUSDT.P'],['ETHUSDT','минимум 300','Открытая свеча']);
+ check('архив: запросов нет',h.calls.length===n&&/^Архив/.test(h.ids.swMeta.textContent));
+ h.ids.swLayer.checked=false;h.ids.swLayer.onchange();check('разметка выключена: пояснение скрыто',h.ids.swNote.hidden===true&&h.probe.current().length===0);
+
+ // Перебор: метки как в structure.js, опора и равные экстремумы как в независимом расчёте, будущее не влияет.
+ h=open(process.argv[2]);await tick();h.ids.swSymbol.oninput();
+ const old=process.argv[3]&&open(process.argv[3]);if(old){await tick();old.ids.swSymbol.oninput()}
+ const [part,parts]=(process.argv[4]||'0/1').split('/').map(Number),total=Number(process.argv[5]||160);
+ let seed,cases=0,ties=0,firsts=0,offscreen=0;const rnd=k=>(seed=(seed*1103515245+12345)%2147483648)%k,bad={};
+ const miss=(k,info)=>{bad[k]??=info};
+ for(let s=part;s<total;s+=parts){
+  seed=1166+s*7919;
+  const size=8+rnd(70),rows=Array.from({length:size},(_,i)=>{const l=90+rnd(s%3?6:14),up=1+rnd(5);return [T0+i*M15,l+up/2,l+up,l,l+up/2]});
+  h.probe.setView('BTCUSDT','15m',rows,'Тест');old&&old.probe.setView('BTCUSDT','15m',rows,'Тест');
+  const end=Math.max(5,size-rnd(6));
+  for(const p of old?[h,old]:[h]){p.ids.swRange.oninput({target:{value:String(end)}})}
+  for(const w of [1,2,3])for(const mode of ['low','high','all']){
+   h.set(w,mode);old&&old.set(w,mode);
+   const cut=rows.slice(0,end),want=marks(cut,w).filter(m=>(mode==='all'||m.low===(mode==='low'))&&m.i>=end-42);
+   if(JSON.stringify(h.probe.current())!==JSON.stringify(want))miss('метки',[s,w,mode]);
+   if(old&&h.picture()!==old.picture())miss('до/после',[s,w,mode]);
+   for(let k=want.length?0:-1;k<want.length;k++){
+    if(k>=0){h.click(k);old&&old.click(k);if(old&&h.picture()!==old.picture())miss('до/после, выбор',[s,w,mode,k])}
+    const q=want[k],low=q?q.low:mode!=='high',note=h.note();cases++;
+    const prev=q&&marks(cut,w).filter(m=>m.low===q.low&&m.i<q.i).at(-1);
+    const at=i=>new Date(T0+i*M15).toISOString().slice(0,16).replace('T',' ');
+    if(prev){if(!note.includes((low?'минимум ':'максимум ')+prev.p+' · свеча '+at(prev.i)+' UTC, доступен с '+at(prev.confirm+1)+' UTC'))miss('опора',[s,w,mode,k,note]);
+     if(note.includes('левее экрана')!==(prev.i<end-42))miss('экран',[s,w,mode,k]);offscreen+=prev.i<end-42}
+    else if(q){firsts++;if(!note.includes('Сравнить не с чем'))miss('первая',[s,w,mode,k])}
+    if(q&&!note.includes('Метка доступна с '+at(q.confirm+1)+' UTC'))miss('доступность',[s,w,mode,k]);
+    const last=!q||!want.some((m,j)=>j>k&&m.low===low);
+    const eq=oracleEqual(cut,w,low,q?(prev?prev.i:-1):end-43,last?end:q.i),said=note.match(/\nРавные (минимумы|максимумы) (\d+) .*При ширине (\d) точка здесь есть/);
+    if((said?Number(said[2]):null)!==eq||said&&(said[1]==='минимумы')!==low)miss('равные',[s,w,mode,k,eq,note]);
+    if(said){ties++;const from=note.match(/Равные \S+ \d+ · (\S+ \S+) и (\S+ \S+) UTC/),i=(Date.parse(from[1].replace(' ','T')+'Z')-T0)/M15,j=(Date.parse(from[2].replace(' ','T')+'Z')-T0)/M15;
+     if(!(i<j)||[i,j].some(x=>cut[x][low?3:2]!==eq)||!marks(cut,Number(said[3])).some(m=>m.low===low&&m.p===eq&&m.i>=i&&m.start<=j)||marks(cut,w).some(m=>m.low===low&&m.p===eq&&m.i>=i&&m.start<=j))miss('место равных',[s,w,mode,k,note])}
+    if(end<size){// Те же закрытые свечи без скрытого продолжения дают тот же текст.
+     h.probe.setView('BTCUSDT','15m',cut,'Тест');if(k>=0)h.click(k);
+     if(h.note()!==note.replace(' Более поздние свечи скрыты и не использованы.','')||note===h.note())miss('будущее',[s,w,mode,k]);
+     h.probe.setView('BTCUSDT','15m',rows,'Тест');h.ids.swRange.oninput({target:{value:String(end)}});
+    }
+   }
+  }
+ }
+ for(const k of ['метки','опора','экран','первая','доступность','равные','место равных','будущее'].concat(old?['до/после','до/после, выбор']:[]))check('перебор · '+k,!bad[k],JSON.stringify(bad[k]));
+ check('перебор содержит нужные случаи',[cases,ties,firsts,offscreen].every(Boolean),[cases,ties,firsts,offscreen].join());
+ console.log('пояснений',cases,'· с равными',ties,'· первых точек',firsts,'· опора левее экрана',offscreen,old?'· график сверен с прежней сборкой':'');
+ console.log(pass+'/'+(pass+fail));if(fail)process.exitCode=2;
+})().catch(e=>{console.error(e);process.exitCode=1});
````
