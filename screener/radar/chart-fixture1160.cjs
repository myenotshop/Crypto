'use strict';
// Reproducible synthetic-only full HTML for isolated QA, not a deployable market build.
// Usage: node chart-fixture1160.cjs /path/to/pinned/screener/radar /new/empty/output
// Only copies of the two build scripts get synthetic input pin substitutions.
// No market or private archive input, no network calls.
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
const {spawnSync}=require('node:child_process'), A=require('node:assert/strict');
const src=path.resolve(process.argv[2]), out=path.resolve(process.argv[3]);
const files=['view.html','radar.js','view.js','history.js','feed.js','focus.js','journal.js',
 'structure.html','structure.js','build.js','pilot.cjs','market-build.cjs','chart-first.cjs','chart-browser1158.cjs'];
const digest=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
if(fs.existsSync(out))throw Error('Output must not exist: '+out);
fs.mkdirSync(out,{recursive:false});
const work=path.join(out,'fixture-src');fs.mkdirSync(work);
const manifest={};
for(const f of files){const source=path.join(src,f);manifest[f]=digest(source);fs.copyFileSync(source,path.join(work,f));}
fs.writeFileSync(path.join(out,'input-sha256.json'),JSON.stringify(manifest,null,2)+'\n',{flag:'wx'});
const utc=(y,m,d,h=0)=>Date.UTC(y,m-1,d,h);
const nday=86400000;
const specs=[
 ['1m',utc(2026,12,27,20),240,60000],
 ['5m',utc(2026,12,27),80,300000],['15m',utc(2026,12,27),96,900000],
 ['1h',utc(2026,12,23),80,3600000],['4h',utc(2026,12,1),80,14400000],
 ['1d',utc(2026,9,1),80,nday],['1w',utc(2025,1,6),80,7*nday],
 ['1M',utc(2019,1,1),80,null],
];
const fixture={};
for(const [f,start,n,step] of specs){
 let t=start;fixture[f]=Array.from({length:n},(_,i)=>{
  // Deterministic artificial fluctuations, no symbol or exchange-derived prices.
  const l=100+(i*13%19)*.25+Math.floor(i/12)*.1;
  const row=[t,l+1,l+3,l,l+2];const d=new Date(t);
  t=step?t+step:Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+1,1);
  return row;
 });
}
fs.writeFileSync(path.join(work,'SYNTHETIC-ONLY.json'),JSON.stringify(fixture),{flag:'wx'});
function run(...args){
 const p=spawnSync(process.execPath,args,{cwd:work,stdio:'inherit',env:{PATH:process.env.PATH,HOME:work}});
 if(p.error||p.status!==0)throw Error('Build failed: '+args.join(' '));
}
function repin(file,original,input){
 const p=path.join(work,file),text=fs.readFileSync(p,'utf8');
 A.equal(text.split(original).length,2,'Expected exactly one original pin in '+file);
 fs.writeFileSync(p,text.replace(original,digest(path.join(work,input))));
}
run('build.js');
run('pilot.cjs','SYNTHETIC-ONLY.json','Fixture-Structure.html');
repin('market-build.cjs','19b233c1e8101a3bb8d07aa7c07248a5ac38f3faade99fffdfc7f1e2e134a5f1','Fixture-Structure.html');
run('market-build.cjs','Fixture-Structure.html','Fixture-Market.html');
repin('chart-first.cjs','a99a7d9b906fd4e7396c6adec8965a69930289241f3bc29ba023e4b2547e0ec2','Fixture-Market.html');
run('chart-first.cjs','Fixture-Market.html','Fixture-Generated.html');
let html=fs.readFileSync(path.join(work,'Fixture-Generated.html'),'utf8');
A.ok(html.includes('<head>')&&html.includes('<body>')&&html.includes('Архив TradingView'));
// Keep synthetic artifacts unmistakable; normal browser opening cannot reach network.
// The real-browser QA harness must explicitly set __ENOT_TEST_FIXTURE__ (and intercept all requests).
html=html.replace('<head>',`<head><script>
if(typeof window!=="undefined"&&!window.__ENOT_TEST_FIXTURE__){
 window.fetch=()=>Promise.reject(new TypeError("СИНТЕТИКА: сеть отключена вне тестового стенда"));
 window.WebSocket=function(){throw new Error("СИНТЕТИКА: сеть отключена")};
}
</script>`).replace('<body>','<body><div style="background:#7a2424;color:white;padding:12px;font:700 16px sans-serif">СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК</div>')
 .replaceAll('Архив TradingView','Архив TradingView (СИНТЕТИКА)');
const p=path.join(out,'Enot-SYNTHETIC.html');fs.writeFileSync(p,html,{flag:'wx'});
const probePath=path.join(out,'Fixture-browser-probe.cjs');
const probe=fs.readFileSync(path.join(work,'chart-browser1158.cjs'),'utf8');
const anchor='page=await context.newPage();';A.equal(probe.split(anchor).length,2);
fs.writeFileSync(probePath,probe.replace(anchor,anchor+'\n await page.addInitScript(()=>{window.__ENOT_TEST_FIXTURE__=true;});'),{flag:'wx'});
for(const f of files)A.equal(digest(path.join(src,f)),manifest[f],'source changed '+f);
console.log('Source unchanged. Synthetic-only output: '+p);
console.log('SHA256 '+digest(p));
