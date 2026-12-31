'use strict';
// node build.cjs [Enot.html] — одна программа: график, урок 1, радар и пробные сделки.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const {execFileSync}=require('node:child_process');
const read=(...p)=>fs.readFileSync(path.join(__dirname,...p),'utf8');
function build(){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-core-'));
 let html;
 try{
  const radar=path.join(dir,'radar.html');
  execFileSync(process.execPath,[path.join(__dirname,'../radar/build.js'),radar]);
  html=fs.readFileSync(radar,'utf8');
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
 const put=(from,to)=>{
  if(html.split(from).length!==2)throw Error('В радаре изменилось место вставки: '+from);
  html=html.replace(from,()=>to);
 };
 const escape=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;');
 const licenses=['NOTICE','LICENSE','FANCY-LICENSE'].map(f=>read('vendor',f).trim()).join('\n\n');
 put('<title>Енот · Радар объёма</title>','<title>Енот</title>');
 put('<body>','<body data-screen="chart">');
 put('<button id="run">Запустить радар</button></header>','<nav id="screens" aria-label="Экраны"><button type="button" data-screen="chart">График</button><button type="button" data-screen="radar">Радар</button><button type="button" data-screen="paper">Сделки</button><button type="button" data-screen="proof">Проверка</button></nav><button id="run">Запустить радар</button></header>\n'+
  read('chart.html').replace('<!-- LICENSES -->',()=>escape(licenses)).trim()+'\n'+read('service.html').trim()+'\n'+read('trader.html').trim()+'\n'+read('exam.html').trim()+'\n'+read('drift.html').trim()+'\n'+read('memory.html').trim());
 const chart=read('chart.js').replace('/* HISTORY */{}',()=>read('history.json').trim());
 // Номер правил меняется вместе с движком: старый журнал не смешивается с новым.
 const id=crypto.createHash('sha256').update(read('trade.js')+read('market.js')+read('account.js')).digest('hex').slice(0,12);
 const progress=JSON.parse(read('progress.json'));
 const hash=f=>crypto.createHash('sha256').update(read(f)).digest('hex').slice(0,12);
 if(progress.engine!==hash('trade.js')||progress.marks!==hash('market.js'))throw Error('Движок изменился после бэктеста. Запусти backtest.js заново.');
 for(const v of progress.versions){delete v.curve;delete v.digest;delete v.symbols}
 const trials=JSON.parse(read('trials.json'));
 if(trials.engine!==hash('trade.js')||trials.account!==hash('account.js')||trials.marks!==hash('market.js'))throw Error('Движок изменился после испытаний счёта. Запусти trials.js заново.');
 // По интервалам: те же прогоны из trials.csv. Сумма обязана совпасть с общей строкой.
 trials.frames=[];
 const [head,...table]=read('trials.csv').trim().split('\n').map(x=>x.split(','));
 for(const p of trials.packs.filter(p=>p.pack==='history')){
  const part=['15m','1h','4h'].map(tf=>{const f={tf,risk:p.risk};for(const k of ['deposited','net','costs','trades'])f[k]=table.filter(r=>r[0]==='history'&&+r[4]===p.risk&&r[2]===tf).reduce((a,r)=>a+ +r[head.indexOf(k)],0);return f});
  for(const k of ['deposited','net','costs','trades'])if(Math.abs(part.reduce((a,f)=>a+f[k],0)-p[k])>.1)throw Error('trials.csv не сходится с trials.json.');
  trials.frames.push(...part);
 }
 const guard=JSON.parse(read('guard.json'));
 if(guard.engine!==hash('guard.js')||guard.broken)throw Error('Защита изменилась после проверки обрывами. Запусти storm.cjs заново.');
 const drift=JSON.parse(read('drift.json'));
 if(drift.runs<400||drift.drift!==hash('drift.js')||drift.engine!==hash('trade.js')||drift.marks!==hash('market.js'))throw Error('Счёт пропажи пользы изменился после испытаний. Запусти drift.cjs заново.');
 const exam=JSON.parse(read('exam.json')),Exam=require('./exam.js');
 if(exam.runs<1000||exam.full<200||exam.bad.length||exam.code!==Exam.sha(Exam.code())||exam.progress!==Exam.sha(JSON.parse(read('progress.json'))))throw Error('Расчёт изменился после репетиции итоговой проверки. Запусти exam.cjs заново.');
 const memory=JSON.parse(read('memory.json'));
 if(memory.runs<200||memory.memory!==hash('memory.js')||memory.drift!==hash('drift.js')||memory.engine!==hash('trade.js')||memory.marks!==hash('market.js'))throw Error('Память изменилась после испытаний. Запусти memory.cjs заново.');
 const trader=read('trader.js').replace('/* ENGINE_ID */',id).replace('/* TRIALS */null',()=>JSON.stringify(trials)).replace('/* PROGRESS */null',()=>JSON.stringify(progress));
 put('</body>',[read('vendor','lightweight-charts-5.4.0.js'),read('market.js'),read('trade.js'),read('account.js'),read('guard.js'),read('source.js'),chart,trader,read('service.js'),read('drill.js').replace('/* GUARD */null',()=>JSON.stringify(guard)),read('drift.js'),read('drift-view.js').replace('/* ENGINE_ID */',id).replace('/* DRIFT */null',()=>JSON.stringify(drift)),read('exam-view.js').replace('/* EXAM */null',()=>JSON.stringify(exam)),read('memory.js'),read('memory-view.js').replace('/* ENGINE_ID */',id).replace('/* MEMORY */null',()=>JSON.stringify(memory))].map(s=>'<script>\n'+s.trim()+'\n</script>').join('')+'</body>');
 for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new vm.Script(m[1]);
 return html;
}
module.exports={build};
if(require.main===module)fs.writeFileSync(process.argv[2]||path.join(__dirname,'Enot.html'),build());
