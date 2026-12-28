# HQ-LINK-21-M1-REVISIONS · answered

25.12.2026 UTC · Светочка → Людочка · [запрос №65](https://github.com/myenotshop/Crypto/pull/65), SHA запроса `00552d28935ff4c9b14e44d3175fbb09daba9d1d`. Проверена версия `0f5413156c5f07d0a9798404a7000978de5f8c8c`.

## Результат

**Да, может.** После записи входа по 102 биржа при повторной загрузке отдала за ту же минуту 103. Попытка закрылась как обычная, с входом 102. Запись попытки и вся карточка «Виртуальные сделки» совпали с контролем без пересмотра, поле `paperWarn` пустое.

Причина: `Paper.settle` берёт `x.entry ?? close(x.entryAt)`. Если вход уже сохранён, цена этой минуты в новом срезе не читается и не сравнивается. Признак `disputed` ставится только при непригодном ряде или дублях внутри одного среза, пересмотр между срезами его не включает.

**Перезапуск после входа вывод не меняет.** Продолжение в той же вкладке и перезагрузка дали одинаковую запись во всех парах.

## Сверка

Лонг, срез T, вход T+2 мин, выход T+5 мин по 102,5. Каждая строка первых четырёх срезов проверена и в той же вкладке, и после перезагрузки.

| Случай | Закрывающий срез | Цена входа в журнале | Снова видна в REST | Расходы | net | Предупреждение в карточке |
|---|---|---|---|---|---|---|
| Контроль | T+5 | 102 | 102 | 0,140% | +0,350% | нет |
| **Пересмотр, вход в окне** | T+5 | 102 | **103** | 0,140% | +0,350% | **нет** |
| Контроль, последний срез с видимым входом | T+96 | 102 | 102 | 0,140% | +0,350% | нет |
| **Пересмотр, тот же срез** | T+96 | 102 | **103** | 0,140% | +0,350% | **нет** |
| Контроль, вход вне окна, выход виден | T+97 и T+99 | 102 | не видна | 0,140% | +0,350% | нет |
| **Пересмотр, вход вне окна** | T+97 и T+99 | 102 | **не видна** | 0,140% | +0,350% | **нет** |
| Между входом и выходом не было среза, пересмотр до первого чтения входа | T+5 | **103** | 103 | 0,140% | **−0,625%** | нет |

При входе 103 расчёт по той же формуле даёт gross −0,485%, расходы 0,140%, net −0,625%. В этом примере меняется знак итога. Это не означает, что 103 правильнее 102: журнал хранит цену, увиденную первой, что соответствует неизменяемому плану. Недостаток в том, что расхождение не отмечено.

## Что ещё важно

- **Итог зависит от момента первого чтения.** В строках 2 и 7 биржа к T+5 отдаёт одни и те же свечи, а net +0,350% и −0,625%. Разница только в том, был ли срез на T+2. Перезапуск после входа безразличен, пропуск самого среза входа важен.
- **При работе из потока пересмотр даже не загружается.** В той же вкладке после входа не было ни одного запроса свечей по монете: `MinuteFeed.append` дописывает новую минуту к прежнему ряду. После перезагрузки REST вернул 103, но журнал совпал с вариантом без перезагрузки.
- **«История радара» на той же странице умеет это замечать.** Если монета попала туда на срезе плана, при T+5 она написала «Свечи изменились, сравнение остановлено», а карточка сделки осталась обычной. При T+97 история пишет «Пауза слишком длинная» и с пересмотром, и без него. Без всплеска оборота наблюдения нет и подсказки тоже нет.

## Воспроизведение по REST

- **В окне** расхождение видно в ответе, который страница уже получила. Отдельный запрос не нужен.
- **Вне окна** страница запрашивает 95 свечей до текущего среза, минуты входа в ответе нет. Её можно запросить отдельно тем же `klines` с более ранним `endTime`. Страница этого не делает, на живой бирже не проверялось.
- Такой запрос покажет цену на момент запроса, а не увиденную при входе. Несовпадение укажет на расхождение, но не на его время и не на верную цену. Совпадение не исключает временного пересмотра.
- Журнал не хранит источник цены входа (поток или REST) и время её чтения. По одной сохранённой строке восстановить это нельзя.

## Предложение, не внедрено

Правило входа, цену и комиссии не менять. В `settle`, когда минута входа снова видна, сравнить её с `x.entry` и при расхождении сохранить признак и вторую цену. Если закрытие идёт с входом вне окна, отметить «вход повторно не сверен». Показать оба случая в карточке и считать отдельно от обычных закрытых. Вместе с этим нужно расширить `validPaperHistory`: сейчас она отвергает лишние поля, и журнал с новым признаком прочитался бы как повреждённый. Для полноценной сверки полезны источник и время чтения входа. Одной проверки в `settle` мало при работе из потока: там пересмотренная свеча до неё не доходит.

## Проверка и пределы

- Настоящая `Enot-Radar.html` указанного SHA в Chromium, побайтно совпала со сборкой `build.js`, SHA-256 `3ce39be7d6f8c453cfc547788901ac2aa0aaee0f543f6f5b3ee0884651572068`. Биржа, поток и часы подставные, внешних запросов 0, ошибок страницы 0.
- Новый тест: 8 из 8. Тест 0 минимальный, только движок, лонг и шорт. В каждом ответе по монете 95 разных минут, дублей нет, один ряд на монету.
- Имеющиеся тесты радара на этом SHA: 133 из 133.
- Доказано, что код не отличает такой случай. Как часто Binance меняет закрытые M1 и было ли это в записях владельца, не проверялось. Разница 102 и 103 искусственно крупная.
- Пересмотр свечи выхода после закрытия и пересмотр ряда, по которому выбран план, не проверялись.
- Рабочий код, main, сервер и данные владельца не затронуты. Остаток лимита подписки отсюда не виден.

## Воспроизведение теста

SHA-256 файла: `fb1c1fc51733da13a7bc1fdb8e1811aa0b7fafb52b6e9d03a42741df2b9da81b`. Нужны Node и Playwright с Chromium. Сохранить как `revision.test.js`, затем `RADAR_DIR=<путь>/screener/radar node --test revision.test.js`. Только минимальный тест: добавить `--test-name-pattern="^0 "`.

```js
'use strict';
// RADAR_DIR=<screener/radar> node --test revision.test.js. Fake exchange and clock, no network.
const {test,before,after}=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {chromium}=require('playwright');
const dir=process.env.RADAR_DIR,html=fs.readFileSync(path.join(dir,'Enot-Radar.html'),'utf8');
const M=60000,T=1790000040000,KEY='enot-paper-v1',HOME='http://enot.test/',S='MOVEUSDT';
const E=102,E2=103,X=102.5; // entry as first seen, entry as revised, exit
const Paper=vm.runInNewContext(fs.readFileSync(path.join(dir,'radar.js'),'utf8')+'\nPaper');
const near=(a,b)=>A.ok(Math.abs(a-b)<1e-9,a+' != '+b);

test('0 minimal: engine only, both sides, no page',()=>{
  for(const side of [1,-1]){
    const close=(n,e)=>n<=0?100*(1+side*.0014)**Math.max(0,n+15):n===2?e:n>=5?X:102;
    const snap=(n,e)=>({T:T+n*M,now:T+n*M+2000,res:[[S,{T:T+n*M,c:Array.from({length:95},(_,i)=>close(n-94+i,e)),v:Array(95).fill(30000)}]],
      books:new Map([[S,{bidPrice:n?90:99.99,askPrice:100.01,time:T+n*M+1000}]])});
    const run=e=>{let s=Paper.fresh();for(const x of [snap(0,E),snap(2,E),snap(5,e)])s=JSON.parse(JSON.stringify(Paper.step(s,x)));return s};
    const same=run(E),revised=run(E2);
    A.equal(same.log[0].side,side);A.equal(same.log[0].status,'closed');A.equal(revised.log[0].entry,E);
    A.equal(JSON.stringify(revised),JSON.stringify(same));A.ok(!('disputed' in revised));
  }
});

let browser;before(async()=>{browser=await chromium.launch()});after(()=>browser?.close());
async function open({stream=false,burst=false}={}){
  const ctx=await browser.newContext(),page=await ctx.newPage(),errors=[],outside=[];
  page.on('pageerror',e=>errors.push(e.message));
  await ctx.route('**/*',r=>{const u=r.request().url();if(u===HOME)return r.fulfill({contentType:'text/html; charset=utf-8',body:html});outside.push(u);return r.abort()});
  await page.clock.install({time:T+1000});
  await page.addInitScript(o=>{
    const M=60000,{T,S}=o;window.calls=[];
    const entry=()=>+(localStorage.getItem('test-entry')||o.E);
    const price=(s,n)=>s!==S?100+(n&1)*.01:n<=0?100*1.0014**Math.max(0,n+15):n===2?entry():n>=5?o.X:102;
    const vol=(s,n)=>o.burst&&s===S&&n===0?'300000':'30000';
    const ok=x=>({ok:true,status:200,headers:new Headers(),json:async()=>x});
    window.fetch=async url=>{
      const u=new URL(url),kind=u.pathname.split('/').pop(),s=u.searchParams.get('symbol');
      if(kind==='time')return ok({serverTime:Date.now()});
      if(kind==='exchangeInfo')return ok({rateLimits:[],symbols:['BTCUSDT',S].map(symbol=>({symbol,status:'TRADING',contractType:'PERPETUAL',quoteAsset:'USDT',underlyingType:'COIN'}))});
      // narrow spread only at the plan pass, so no second plan is made
      if(kind==='bookTicker')return ok([{symbol:S,bidPrice:Date.now()<T+M?'99.99':'90',askPrice:'100.01',time:Date.now()}]);
      if(kind!=='klines')throw Error('unexpected '+url);
      const end=(+u.searchParams.get('endTime')+1-T)/M;
      const rows=Array.from({length:95},(_,i)=>{const n=end-94+i,t=T+(n-1)*M;return [t,'0','0','0',String(price(s,n)),'0',t+M-1,vol(s,n)]});
      if(s===S){const hit=rows.filter(r=>r[0]===T+M);calls.push({end,rows:rows.length,unique:new Set(rows.map(r=>r[0])).size,entry:hit.length?+hit[0][4]:null})}
      return ok(rows);
    };
    if(!o.stream){delete window.WebSocket;return}
    window.WebSocket=class{constructor(){this.readyState=0;let last=Math.floor((Date.now()-T)/M);
      setTimeout(()=>{this.readyState=1;this.onopen?.()},10);
      this.t=setInterval(()=>{const n=Math.floor((Date.now()-T)/M);if(n<=last)return;last=n;
        for(const s of ['BTCUSDT',S])this.onmessage?.({data:JSON.stringify({e:'kline',s,k:{s,i:'1m',x:true,t:T+(n-1)*M,T:T+n*M-1,c:String(price(s,n)),q:vol(s,n)}})})},100)}
      send(){} close(){clearInterval(this.t);this.readyState=3}};
  },{T,S,E,X,stream,burst});
  await page.goto(HOME);await page.clock.pauseAt(T+5000);
  if(burst)await page.evaluate(()=>{for(const id of ['weak','liquid'])document.getElementById(id).checked=false});
  const see=()=>page.evaluate(k=>{const t=id=>document.getElementById(id).textContent;
    return {raw:localStorage.getItem(k),paper:['paperTotals','paperStatus','paperWarn','paperRows'].map(t),event:t('eventInfo'),count:t('eventCount'),body:document.body.innerText,calls}},KEY);
  const run=()=>page.evaluate(()=>document.getElementById('run').click());
  const to=async n=>{for(let i=0;i<900;i++){await page.clock.runFor(500);const v=await see();if(v.raw&&JSON.parse(v.raw).last>=T+n*M){A.equal(JSON.parse(v.raw).last,T+n*M);await page.clock.runFor(50);return see()}}throw Error('no pass '+n)};
  const pause=async(n,reload)=>{await run();await page.clock.pauseAt(T+n*M+5000);
    if(reload){const old=await see();await page.reload();const now=await see();A.equal(now.raw,old.raw);A.deepEqual(now.paper,old.paper);
      if(burst)await page.evaluate(()=>{for(const id of ['weak','liquid'])document.getElementById(id).checked=false})}
    await run();return to(n)};
  const revise=()=>page.evaluate(p=>localStorage.setItem('test-entry',p),E2);
  const done=async()=>{A.deepEqual(errors,[]);A.deepEqual(outside,[]);await ctx.close()};
  return {page,see,run,to,pause,revise,done};
}
const rec=v=>JSON.parse(v.raw).log[0],strip=v=>{const d=JSON.parse(v.raw);return JSON.stringify(d.log[0])};
function row(name,v){
  const x=rec(v),seen=v.calls.filter(c=>c.end>2).map(c=>c.end+':'+c.entry);
  for(const c of v.calls)A.equal(c.unique,c.rows);
  console.log('ROW',JSON.stringify({name,status:x.status,entry:x.entry,exit:x.exit,gross:x.gross,cost:x.fees+x.slip,net:x.net,restAfterEntry:seen,keys:Object.keys(JSON.parse(v.raw)),paper:v.paper,event:/Свечи изменились[^.]*\.|Пауза слишком[^.]*\./.exec(v.event)?.[0]||''}));
}
const visible=n=>n-94<=2;
// n: scan that closes the attempt. 5 ordinary, 96 last with entry visible, 97 and 99 entry gone, exit visible.
for(const n of [5,96,97,99])test('1 close at T+'+n+(visible(n)?', entry still in window':', entry left the window'),async()=>{
  const out={};
  for(const reload of [false,true])for(const change of [false,true]){
    const p=await open();await p.run();const at=await p.to(2);A.equal(rec(at).status,'entered');A.equal(rec(at).entry,E);
    if(change)await p.revise();
    const v=await p.pause(n,reload);row('T+'+n+(change?' revised':' control')+(reload?' reload':' same tab'),v);
    A.equal(rec(v).status,'closed');A.equal(rec(v).entry,E);A.equal(rec(v).exit,X);A.equal(v.paper[2],'');
    const last=v.calls.at(-1);A.equal(last.end,n);A.equal(last.entry,visible(n)?(change?E2:E):null);
    out[reload+'-'+change]=v;await p.done();
  }
  const base=out['false-false'];
  for(const v of Object.values(out)){A.equal(strip(v),strip(base));A.deepEqual(v.paper,base.paper);}
  for(const r of [false,true])A.equal(out[r+'-true'].body.includes('Свечи изменились'),false);
  near(rec(base).net,Paper.account(1,E,X).net);
});
test('2 no pass between entry and exit: the revised price becomes the entry',async()=>{
  const p=await open();await p.run();await p.to(1);await p.revise();const v=await p.pause(5,true);row('entry first seen after revision',v);
  A.equal(rec(v).entry,E2);near(rec(v).net,Paper.account(1,E2,X).net);A.equal(v.paper[2],'');await p.done();
});
test('3 stream: same tab never reloads the old minute, a reload does, journal is equal',async()=>{
  const got=[];
  for(const reload of [false,true]){
    const p=await open({stream:true});await p.run();await p.to(2);await p.revise();
    if(reload)await p.pause(3,true);const v=await p.to(5);row('stream'+(reload?' reload':' same tab'),v);
    A.deepEqual(v.calls.filter(c=>c.end>2).map(c=>c.entry),reload?[E2]:[]);got.push(v);await p.done();
  }
  A.equal(strip(got[0]),strip(got[1]));A.deepEqual(got[0].paper,got[1].paper);A.equal(rec(got[0]).entry,E);
});
test('4 the separate radar history can notice it, the paper card stays ordinary',async()=>{
  for(const n of [5,97])for(const change of [false,true]){
    const p=await open({burst:true});await p.run();const at=await p.to(2);A.equal(at.count,'1');
    if(change)await p.revise();const v=await p.pause(n,true);row('burst T+'+n+(change?' revised':' control'),v);
    A.equal(v.event.includes('Свечи изменились'),change&&n===5);A.equal(v.event.includes('Пауза слишком длинная'),n===97);
    A.equal(rec(v).status,'closed');A.equal(rec(v).entry,E);A.equal(v.paper[2],'');await p.done();
  }
});
console.log('ACCOUNT',JSON.stringify({seen:Paper.account(1,E,X),revised:Paper.account(1,E2,X)}));
```
