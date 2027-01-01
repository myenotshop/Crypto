// Вкладка «Проверка»: пропала ли польза. Числа из drift.json, журнал пробной сделки или службы только читается.
(()=>{
const D=/* DRIFT */null,$=id=>document.getElementById(id),f=x=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(3).replace('.',','),pct=x=>(x*100).toFixed(1).replace('.',',')+'%';
const term=m=>m===null?'дольше 10 лет':m<1?'меньше месяца':m<18?'около '+Math.round(m)+' мес.':'около '+(m/12).toFixed(1).replace('.',',')+' года';
const proved=D.net.interval[0]>0,rough=D.gross.interval[0]>0,own=D.table.find(x=>x.pool==='six'&&x.edge===null);
$('drVerdict').textContent=proved?'Польза на истории есть, слежу за ней':'Польза не доказана, пропадать пока нечему';
$('drWhy').textContent='Основная версия на истории: после расходов '+f(D.net.mean)+' R на сделку, диапазон от '+f(D.net.interval[0])+' до '+f(D.net.interval[1])+'. До расходов '+f(D.gross.mean)+' R, от '+f(D.gross.interval[0])+' до '+f(D.gross.interval[1])+(rough?'.':', то есть и там польза не доказана.')+' Такую слабую пользу Енот терял бы незаметно: тревога '+(own.lostMonths===null?'не пришла бы и за 10 лет.':'в половине случаев пришла бы позже чем через '+(own.lostMonths/12).toFixed(1).replace('.',',')+' года.');
for(const x of D.table.filter(x=>x.pool==='six')){
 const one=D.table.find(y=>y.pool==='one'&&y.edge===x.edge),tr=document.createElement('tr');if(x.edge===null)tr.dataset.main='';
 for(const c of [x.edge===null?f(D.gross.mean)+' R · как у Енота до расходов':f(x.edge)+' R',term(x.lostMonths),term(x.holdsMonths),x.edge===null?'—':term(one.lostMonths),pct(x.falseAlarm)]){const td=document.createElement('td');td.textContent=c;tr.append(td)}
 $('drRows').append(tr);
}
$('drRuns').textContent=D.runs;
const words={none:'сравнивать не с чем, польза на истории не доказана',other:'для этой монеты, срока или версии правил польза не проверялась',lost:'польза пропала или была завышена',holds:'держится, польза выше половины заявленной',unknown:'не знаю, данных мало'};
async function live(){
 let log=null;try{log=JSON.parse(localStorage.getItem('enot-trial-v1'))}catch{}
 try{
  // Служба ведёт сделку без экрана, поэтому её журнал главнее пробной сделки в браузере.
  log=await window.EnotKeep?.()||log;
  if(!log||!Array.isArray(log.events))throw 0;
  const list=log.events.filter(e=>e.type==='exit').map(e=>({id:String(e.opened),opened:e.opened,closed:e.t,r:e.netR}));
  if(log.state?.pos)list.push({id:String(log.state.pos.t),opened:log.state.pos.t,closed:0,r:null});
  // Обещание относится только к тем правилам, монетам и сроку, на которых его проверили.
  const same=log.tf==='1h'&&log.engine==='/* ENGINE_ID */'&&D.symbols.includes(log.symbol),x=same?Drift.watch({mu:D.net.mean,low:D.net.interval[0],from:log.since},list,Date.now()):{state:'other'};
  const seen=list.filter(e=>e.r!==null).length;
  $('drLive').textContent=(log.name||'Пробная сделка')+': закрыто '+seen+', открыто '+(list.length-seen)+'. Ответ: '+words[x.state]+'.';$('drift').dataset.state=x.state;
 }catch{$('drLive').textContent='Пробная сделка не включена или журнал не читается.';$('drift').dataset.state='empty'}
}
document.getElementById('screens').addEventListener('click',live);setInterval(()=>{if(document.body.dataset.screen==='proof'&&!document.hidden)live()},15000);live();
})();
