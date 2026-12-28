'use strict';
const fs=require('node:fs'),path=require('node:path');
const {validate,next}=require('./structure.js');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const src=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const cut=Date.parse('2026-12-28T00:00:00Z');
const archive={};
for(const f of ['1m','5m','15m','1h','4h','1d','1w','1M']){
 const bars=src[f].filter(x=>next(x[0],f)<=cut);
 if(!bars.length||!bars.every(a=>a.length===5&&a.every(Number.isFinite)))throw Error(f);
 archive[f]=validate(bars,f);
}
const bars=archive['1m'], m=[];
for(let i=0;i+2<bars.length;){
 if(bars[i][0]%180000){i++;continue}
 const part=bars.slice(i,i+3);
 m.push([part[0][0],part[0][1],Math.max(...part.map(b=>b[2])),Math.min(...part.map(b=>b[3])),part[2][4]]);
 i+=3
}
archive['3m']=validate(m,'3m');
const html=read('Enot-Radar.html').replace('<title>Енот · Радар объёма','<title>Енот · Структура и радар').replace('</header>',()=>'</header>\n'+read('structure.html')).replace('</body>',()=>'<script>\n'+read('structure.js').replace('/* SNAPSHOT */{}',()=>JSON.stringify(archive))+'\n</script></body>');
if(!html.includes('id="enotSwing"')||!html.includes('const archive={"1m"'))throw Error('build');
fs.writeFileSync(process.argv[3],html);
