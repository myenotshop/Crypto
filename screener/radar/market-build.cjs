'use strict';
// node market-build.cjs Enot-Structure.html Enot-Market.html
// Only add public market updates to the pinned pilot. Keep archive and labels intact.
const fs=require('node:fs'), crypto=require('node:crypto');
let html=fs.readFileSync(process.argv[2],'utf8');
if(crypto.createHash('sha256').update(html).digest('hex')!=='19b233c1e8101a3bb8d07aa7c07248a5ac38f3faade99fffdfc7f1e2e134a5f1')throw Error('Unexpected pilot version');
function substitute(s,t){
 if(html.split(s).length!==2)throw Error('Expected unique '+s);
 html=html.replace(s,()=>t);
}
substitute('<div class="swLine swPad" id="swPeriods"',`<div class="swLine swPad" style="background:#152638;border-block:1px solid #294055;padding-block:10px">
<button id="swAuto" type="button" aria-pressed="false" style="color:#071b1a;background:#6be2bf;font-weight:700">Включить рынок</button>
<strong id="swPrice" style="font-variant-numeric:tabular-nums;color:#f3f8ff"></strong>
<span id="swFeed" style="font-size:13px;color:#c5d2e6" role="status">Автообновление выключено · Binance Futures · каждые 10 с</span></div>
<div class="swLine swPad" id="swPeriods"`);
substitute('async function load(period,refresh=false){',`
// Single in-flight request. Every manual selection invalidates the previous job.
let active=false,timer,failures=0,requested=f;
const note=(s,color='#c5d2e6')=>{
 el('Feed').textContent=s;
 if(el('Feed').style)el('Feed').style.color=color;
};
function stopFeed(message){
 clearTimeout(timer);
 if(job){job.abort();job=null}
 active=false;failures=0;
 el('Auto').textContent='Включить рынок';
 el('Auto').setAttribute('aria-pressed','false');
 el('Price').textContent='';
 note(message);
}
function pauseFeed(){
 if(active||job){stopFeed('Пауза · на экране сохранённый график');el('Status').textContent=''}
}
el('Auto').onclick=()=>{
 if(active){pauseFeed();return}
 active=true;
 el('Auto').textContent='Пауза';
 el('Auto').setAttribute('aria-pressed','true');
 load(f,true)
};
el('Symbol').oninput=pauseFeed;
document.addEventListener('visibilitychange',()=>{
 if(!active)return;
 if(!document.hidden){load(requested,true);return}
 clearTimeout(timer);
 if(job){job.abort();job=null}
 el('Price').textContent='';el('Status').textContent='';
 note('Вкладка скрыта · обновление при возврате')
});
async function load(period,refresh=false){
 clearTimeout(timer);requested=period;
 if(active){
  refresh=true;
  note('Проверяю данные Binance…');el('Price').textContent=''
 }
`);
substitute("el('Status').textContent='Введи тикер, например BTC.';", "stopFeed('Проверь монету');el('Status').textContent='Введи тикер, например BTC.';");
substitute('const data=await market(sym,period,get,ctrl.signal);',`
  let serverTime,price,seenTrades=false;
  const start=Date.now();
  const read=async(path,signal)=>{
   const response=await get(path,signal);
   if(path==='time')serverTime=response.serverTime;
   if(path.startsWith('klines?')){
    const last=response.at(-1);
    if(last && last[0]<=serverTime && last[6]>=serverTime)price=Number(last[4])
   }
   if(path.startsWith('aggTrades?')&&!seenTrades){
    seenTrades=true;price=Number(response.at(-1)?.p)
   }
   return response
  };
  const data=await market(sym,period,read,ctrl.signal);
  if(Date.now()-start>15000)throw Error('Ответ занял больше 15 с.');
`);
substitute("el('Status').textContent='';\n }catch(e){",`
  el('Status').textContent='';failures=0;
  if(active){
   el('Price').textContent=sym+' · '+(Number.isFinite(price)&&price>0?value(price)+' USDT':'цена недоступна');
   note('Binance · получено на '+stamp(serverTime,true)+' UTC · каждые 10 с · разметка по закрытым свечам','#6be2bf')
  }
 }catch(e){`);
substitute("}finally{if(job===ctrl)job=null}",`
  if(job===ctrl&&active){
   failures++;
   if(e.fatal||failures>=4)stopFeed('Связь не подтверждена · автообновление остановлено');
   else note('Нет свежих данных · повтор через '+(10*2**failures)+' с','#ffc36c')
  }
 }finally{
  if(job===ctrl){
   job=null;
   if(active&&!document.hidden)timer=setTimeout(()=>load(requested,true),10000*2**failures)
  }
 }`);
substitute('function move(t){if(rows.length)', 'function move(t){pauseFeed();if(rows.length)');
substitute("if(!m)return;chosen=Number(m.dataset.mark)", "if(!m)return;pauseFeed();chosen=Number(m.dataset.mark)");
fs.writeFileSync(process.argv[3],html,{flag:'wx'});
