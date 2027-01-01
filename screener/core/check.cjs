'use strict';
// node check.cjs — сборка, расчёты, весь радар и настоящий браузер. Нужны Node 22+, python3 и Playwright.
// node check.cjs --no-browser — без браузера.
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process'),{build}=require('./build.cjs');
if(build()!==fs.readFileSync(path.join(__dirname,'Enot.html'),'utf8'))throw Error('Enot.html отличается от исходников. Запусти node build.cjs.');
{let n={};try{n=JSON.parse(fs.readFileSync(path.join(__dirname,'night.json'),'utf8'))}catch{}if(n.engine!==require('./night.cjs').engine()||n.stories<3000||n.broken!==0)throw Error('Случайные ночи считаны не на этой версии службы. Запусти node night.cjs 3000.')}
const python=process.platform==='win32'?'python':'python3';
const jobs=[['загрузка истории',['-m','unittest','test_candles'],python],['что уже видели',['-B','-m','unittest','discover','-s','seen'],python],['расчёты',['--test','market.test.js','trade.test.js','account.test.js','backtest.test.js','guard.test.js','keeper.test.js','lag.test.js','drift.test.js','memory.test.js']],['радар',['../radar/check.cjs','2']]];
// Экран и служба ждут по часам, поэтому идут по одному, когда расчёты закончились: вместе с ними не успевают.
const timed=process.argv.includes('--no-browser')?[]:[['браузер',['--test','page.test.cjs']],['служба',['--test','service.test.cjs']]];
const run=([name,args,program=process.execPath])=>new Promise(ok=>{
 const p=spawn(program,args,{cwd:__dirname});let log='';
 p.stdout.on('data',d=>log+=d);p.stderr.on('data',d=>log+=d);
 p.on('close',code=>{
  if(code){process.exitCode=1;console.log(log)}
  console.log(name+(code?' · НЕ ПРОЙДЕНО':' · пройдено')+' · '+(log.match(/(?:pass |"pass":|Ran )(\d+)/)?.[1]??'?'));
  ok();
 });
});
(async()=>{await Promise.all(jobs.map(run));for(const job of timed)await run(job)})();
