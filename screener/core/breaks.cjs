'use strict';
// node breaks.cjs — нарочно портит счёт по одному месту во временной копии. Каждую порчу должны поймать account.test.js или trade.test.js.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{execFile}=require('node:child_process');
const list=[
 ['пополнение считается заработком','account.js','s.deposited+=e.amount;',''],
 ['пополнение не попало на счёт','account.js','s.equity+=e.amount;',''],
 ['пополнение скрывает просадку','account.js','peak+=e.amount','0'],
 ['процент от начальной суммы','account.js','s[k]/s.deposited','s[k]/s.start'],
 ['убыток без знака','account.js','s.lost-=e.net','s.lost+=e.net'],
 ['просадка от начала','account.js','peak=Math.max(peak,s.equity);',''],
 ['наибольшая просадка забыта','account.js','s.drop=Math.max(s.drop,peak-s.equity)','s.drop=peak-s.equity'],
 ['прогоны с пополнением не считаются','account.js','s.broke+=x.refills>0','0'],
 ['общий итог без внесённого','account.js',"['start','deposited',","['start',"],
 ['пополнение выключено','trade.js','times>(cfg.refill?10:0)','times>0'],
 ['пополнение каждый раз','trade.js','let times=0;','let times=1;'],
 ['граница 5 USDT сдвинута','trade.js','cfg.least*(1-1e-9)','cfg.least*1.01'],
 ['внесённое не записано','trade.js','state.deposited+=state.start;',''],
 ['число пополнений не записано','trade.js','state.refills++;',''],
 ['нет записи о пополнении','trade.js',"out.push({type:'refill'","[].push({type:'refill'"],
 ['бесполезное пополнение','trade.js',"{skip('money');continue}",'times=1'],
 ['пополнение не на начальную сумму','trade.js','state.equity+=state.start;','state.equity+=1000;'],
 ['округление на границе','trade.js','cfg.least*(1-1e-9)','cfg.least'],
 ['план теряется при пропуске свечи','trade.js',"const p=state.plan,risk","const p=state.plan;state.plan=null;const risk"],
 ['вход меньше 5 USDT','trade.js','else if(!enough(state.equity,o,p.stop,cfg))','else if(false)'],
 ['цена из пустой свечи','trade.js','while(rows[i][5]===0&&rows[i][0]>p.t)i--;',''],
 ['риск не зависит от настройки','trade.js','(cfg.stake||equity)*cfg.risk','(cfg.stake||equity)*.01'],
 ['риск без расходов','trade.js','/(Math.abs(price-stop)+side(cfg)*(price+stop))','/Math.abs(price-stop)'],
 ['позиция больше счёта','trade.js',',equity*cfg.leverage/price)',')'],
 ['постоянный риск от остатка','trade.js','(cfg.stake||equity)','equity'],
 ['граница постоянного риска','trade.js','equity>=(cfg.stake||0)*cfg.risk*(1-1e-9)','true'],
 ['снятая монета: план остался','trade.js'," state.plan=null;\n const p=state.pos;let i"," const p=state.pos;let i"],
 ['снятая монета: по входу','trade.js','let price=rows[i][4];','let price=p.entry;'],
 ['плохой исход без стопа','trade.js','Math.min(p.stop,...day','Math.min(...day'],
 ['плохой исход для шорта','trade.js','Math.max(p.stop,...day.map(r=>r[2]))','Math.min(p.stop,...day.map(r=>r[2]))'],
 ['плохой исход за всю сделку','trade.js','r[0]>=M.next(rows[i][0],tf)-864e5','true'],
 ['плохой исход без цен','trade.js','Math.min(p.stop,...day.map(r=>r[3]))','p.stop'],
];
const run=([name,file,from,to])=>new Promise(ok=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-break-'));
 for(const f of ['trade.js','account.js','market.js','history.json','verify.py','account.test.js','trade.test.js'])fs.copyFileSync(path.join(__dirname,f),path.join(dir,f));
 if(file){const text=fs.readFileSync(path.join(dir,file),'utf8');if(text.split(from).length!==2){fs.rmSync(dir,{recursive:true});return ok([name,'место не найдено'])}fs.writeFileSync(path.join(dir,file),text.replace(from,()=>to))}
 execFile(process.execPath,['--test','account.test.js','trade.test.js'],{cwd:dir},e=>{fs.rmSync(dir,{recursive:true,force:true});ok([name,e?'поймано':'пропущено'])});
});
(async()=>{
 if((await run(['без порчи']))[1]!=='пропущено')throw Error('Целый код не проходит тесты, проверка ничего не значит.');
 const out=[],queue=[...list];await Promise.all([1,2,3].map(async()=>{while(queue.length)out.push(await run(queue.shift()))}));
 const bad=out.filter(x=>x[1]!=='поймано');console.log('порч',out.length,'поймано',out.length-bad.length);for(const x of bad)console.log('НЕ ПОЙМАНО',...x);if(bad.length)process.exitCode=1;
})();
