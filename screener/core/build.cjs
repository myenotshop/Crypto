'use strict';
// node build.cjs [Enot.html] — одна программа: график, урок 1, радар и пробные сделки.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),vm=require('node:vm');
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
 put('<button id="run">Запустить радар</button></header>','<nav id="screens" aria-label="Экраны"><button type="button" data-screen="chart">График</button><button type="button" data-screen="radar">Радар</button><button type="button" data-screen="paper">Пробные сделки</button></nav><button id="run">Запустить радар</button></header>\n'+
  read('chart.html').replace('<!-- LICENSES -->',()=>escape(licenses)).trim());
 const chart=read('chart.js').replace('/* HISTORY */{}',()=>read('history.json').trim());
 put('</body>',[read('vendor','lightweight-charts-5.4.0.js'),read('market.js'),chart].map(s=>'<script>\n'+s.trim()+'\n</script>').join('')+'</body>');
 for(const m of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new vm.Script(m[1]);
 return html;
}
module.exports={build};
if(require.main===module)fs.writeFileSync(process.argv[2]||path.join(__dirname,'Enot.html'),build());
