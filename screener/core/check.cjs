'use strict';
// node check.cjs — сборка, расчёты, весь радар и настоящий браузер. Нужны Node 22+, python3 и Playwright.
// node check.cjs --no-browser — без браузера.
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process'),{build}=require('./build.cjs');
if(build()!==fs.readFileSync(path.join(__dirname,'Enot.html'),'utf8'))throw Error('Enot.html отличается от исходников. Запусти node build.cjs.');
const jobs=[['расчёты',['--test','structure.test.js','market.test.js','trade.test.js','backtest.test.js']],['радар',['../radar/check.cjs','2']]];
if(!process.argv.includes('--no-browser'))jobs.push(['браузер',['--test','page.test.cjs']]);
for(const [name,args] of jobs){
 const p=spawn(process.execPath,args,{cwd:__dirname});let log='';
 p.stdout.on('data',d=>log+=d);p.stderr.on('data',d=>log+=d);
 p.on('close',code=>{
  if(code){process.exitCode=1;console.log(log)}
  console.log(name+(code?' · НЕ ПРОЙДЕНО':' · пройдено')+' · '+(log.match(/(?:pass |"pass":)(\d+)/)?.[1]??'?'));
 });
}
