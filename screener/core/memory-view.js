// Вкладка «Проверка»: помогает ли память. Числа из memory.json, журнал пробной сделки или службы только читается.
(()=>{
const D=/* MEMORY */null,$=id=>document.getElementById(id),HOUR=36e5,f=(x,n=3)=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(n).replace('.',','),pct=x=>(x*100).toFixed(1).replace('.',',')+'%';
const average=x=>x!==0&&Math.abs(x)<.0005?(x>0?'+':'')+String(+x.toPrecision(8)).replace('.',','):f(x);
const bank=Memory.unpack(D),list=bank.list,byId=new Map(list.map(c=>[c.id,c]));
const term=m=>m===null?'дольше 10 лет':m<1?'меньше месяца':m<18?'около '+Math.round(m)+' мес.':m>=58?'около '+Math.round(m/12)+' лет':'около '+(m/12).toFixed(1).replace('.',',')+' года',R=D.real,speaks=R.state==='speaks';
$('memory').dataset.state=R.state;
$('meVerdict').textContent=speaks?'Память помогает, Енот её слушает':'Память не помогает, Енот молчит';
if(![R.yesR,R.noR,R.gap,D.chance.low,D.chance.high].every(Number.isFinite)){
 $('meWhy').textContent='Недостаточно данных, чтобы сравнить ответы памяти и перемешанный контроль.';
}else $('meWhy').textContent='На истории память ответила «похожие были прибыльны» в '+R.yes+' сделках, их итог '+f(R.yesR)+' R на сделку. Ответ «убыточны» — '+R.no+' сделок, итог '+f(R.noR)+' R. '+(R.gap>0?'Разница в нужную сторону':'Разница в обратную сторону')+', '+f(R.gap)+' R. У памяти, где признаки перемешаны, она бывает от '+f(D.chance.low)+' до '+f(D.chance.high)+' R. '+(R.gap>D.chance.high?'Это больше случайного.':'Пользы от памяти не видно.');
const world=(name,edge)=>D.table.find(x=>x.name===name&&x.edge===edge);
for(const edge of [.1,.2,.4]){
 const keep=world('keep',edge),flip=world('flip',edge),tr=document.createElement('tr');
 for(const c of [f(edge,1)+' и '+f(-edge,1)+' R',pct(keep.spoke),term(keep.firstMonths),flip.talking<.2?'мало случаев':term(flip.quietMonths)]){const td=document.createElement('td');td.textContent=c;tr.append(td)}
 $('meRows').append(tr);
}
$('meFalse').textContent=pct(Math.max(...['own','even','lift'].map(n=>world(n,0).spoke)));$('meNaive').textContent=pct(Math.min(world('own',0).naive,world('even',0).naive));$('meLeak').textContent=pct(world('replay',0).spoke);$('meGap').textContent=f(world('replay',0).yesR-world('replay',0).noR);$('meRuns').textContent=D.runs;
const day=t=>new Date(t).toISOString().slice(0,10).split('-').reverse().join('.'),way=d=>d>0?'лонг':'шорт',said={yes:'похожие были прибыльны',no:'похожие были убыточны',unknown:'не знаю, похожих мало'};
const why={open:'исход ещё не известен',near:'закончились меньше недели назад, это то же движение',old:'старше года',copy:'копия другого случая',blank:'мало истории',far:'не похожи',self:'сама эта сделка'};
function show(title,q){
 if(q.opened<bank.from){
  $('meCase').textContent=title+' Вопрос раньше сохранённого окна памяти.';$('meCase').dataset.answer='unknown';$('meList').replaceChildren();$('meLeft').textContent='';return;
 }
 const a=Memory.screen(bank,q);
 const result=a.why==='blank'?'не знаю, мало истории для вопроса':a.answer==='no'&&a.value>=0?'средний результат не превысил порог':said[a.answer];
 $('meCase').textContent=title+' Похожих '+a.chosen.length+', они из '+a.weeks+' разных недель'+(a.value===null?'':', в среднем '+average(a.value)+' R')+'. Память: '+result+'.'+(speaks?'':' На решение это не влияет.');$('meCase').dataset.answer=a.answer;
 $('meList').replaceChildren(...a.chosen.slice(0,5).map(c=>{const x=byId.get(c.id),li=document.createElement('li');li.textContent=x.symbol.slice(0,-4)+' · '+way(x.d)+' '+day(x.opened)+' · '+f(x.r,2)+' R · непохожесть '+c.far.toFixed(2).replace('.',',');return li}));
 const left=Object.entries(a.left).filter(x=>x[1]).map(([k,n])=>why[k]+' — '+n);
 $('meLeft').textContent=left.length?'Не взяты: '+left.join('; ')+'.':'';
}
const last=list.at(-1),sample=()=>show('Пример, последняя сделка истории: '+last.symbol.slice(0,-4)+', '+way(last.d)+' '+day(last.opened)+'.',last);
let known='';
async function live(){
 let log=null;try{log=JSON.parse(localStorage.getItem('enot-trial-v1'))}catch{}
 try{log=await window.EnotKeep?.()||log}catch{log=null}
 const p=log?.state?.pos;
 if(!p||log.tf!=='1h'||log.engine!=='/* ENGINE_ID */'||!D.symbols.includes(log.symbol)){if(known!=='sample'){known='sample';sample()}return}
 const id=log.symbol+' '+p.t;if(known===id)return;known=id;
 try{
  // Свечи до входа: последняя закрыта ровно к моменту входа, будущего в них нет.
  const raw=await get('klines?symbol='+encodeURIComponent(log.symbol)+'&interval=1h&endTime='+(p.t-1)+'&limit=200'),rows=Market.validate(raw.map(x=>[x[0],...x.slice(1,5).map(Number),Number(x[7])]),'1h');
  if(known!==id)return;
  if(rows.at(-1)?.[0]!==p.t-HOUR)throw 0;
  show('Открытая сделка: '+log.symbol.slice(0,-4)+', '+way(p.d)+' '+day(p.t)+'.',{id,opened:p.t,x:Memory.features(rows,rows.length-1,p.d,p.stop)});
 }catch{if(known===id){known='';$('meCase').textContent='Открытая сделка: свечи до входа не получены, сравнить не с чем.';$('meCase').dataset.answer='unknown';$('meList').replaceChildren();$('meLeft').textContent=''}}
}
const wake=()=>{if(document.body.dataset.screen==='proof'&&!document.hidden)live()};
sample();known='sample';document.getElementById('screens').addEventListener('click',()=>setTimeout(wake));setInterval(wake,60000);wake();
})();
