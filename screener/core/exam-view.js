// Вкладка «Проверка»: есть ли что проверять. Числа из exam.json, ничего не считает и не открывает.
(()=>{
const D=/* EXAM */null,$=id=>document.getElementById(id),f=(x,n=3)=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(n).replace('.',','),T=D.today,b=T.best;
const names={'15m':'15 минут','1h':'1 час','4h':'4 часа'},pct=x=>(x*100).toFixed(1).replace('.',',')+'%';
const term=y=>y===null?'дольше 10 лет':y<1?'полгода':y===1?'год':y===1.5?'полтора года':String(y).replace('.',',')+(y%1?' года':y<5?' года':' лет');
$('exam').dataset.able=T.able;
$('exVerdict').textContent=T.able?'Есть что проверять, решает Стас':'Проверять нечего';
$('exWhy').textContent=T.able?'Допущено версий: '+T.able+' из '+T.tried+'. Протокол записывается до новых данных.':'Ни у одной из '+T.tried+' версий польза после расходов не доказана. Лучшая из них, '+names[b.tf]+', точка ±'+b.width+': '+f(b.netR)+' R на сделку, диапазон от '+f(b.interval[0])+' до '+f(b.interval[1])+'. Новые данные тратить не на что.';
const row=(box,cells)=>{const tr=document.createElement('tr');for(const c of cells){const td=document.createElement('td');td.textContent=c;tr.append(td)}$(box).append(tr)};
for(const x of [...D.terms].reverse())row('exTerms',[f(x.mu,2)+' R',...x.years.map(term)]);
const say={nothing:'проверять нечего',yes:'польза есть',less:'есть, но меньше заявленной',loss:'убыточна',no:'заявленной пользы нет',unknown:'данных не хватило',long:'не проверить за 10 лет'};
const worlds={none:['Случайный, пользы нет','проверять нечего'],fooled:['Случайный, отбор нарочно обманут','пользы нет'],costs:['Польза есть, но её съели расходы, отбор обманут','пользы нет'],useful:['Тренд, польза есть и после расходов','польза есть'],rough:['Польза есть, цена прыгает через стоп, одну монету сняли','польза есть'],gone:['Польза была, на новых данных пропала','пользы нет']};
for(const x of D.routes)row('exRoutes',[...worlds[x.name],Object.entries(x.answers).sort((a,b)=>b[1]-a[1]).map(([k,n])=>say[k]+' — '+n).join(', ')+' из '+x.runs]);
const kept=D.falseYes.filter(x=>x.kept),rare=D.falseYes.find(x=>x.world==='rare'),most=k=>Math.max(...kept.map(x=>x[k]/x.runs));
$('exRuns').textContent=D.runs;$('exFalse').textContent=pct(most('yes'));$('exNaive').textContent=Math.round(Math.min(...kept.map(x=>x.watch/x.runs))*100)+'–'+Math.round(most('watch')*100)+'%';$('exRare').textContent=pct(rare.yes/rare.runs);
})();
