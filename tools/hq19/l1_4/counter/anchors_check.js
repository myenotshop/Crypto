'use strict';
// node anchors_check.js ПУТЬ_К_anchors.js points.json СВЕЧИ.json SUI_BTC.json — встречная проверка разделения дат в CONF.
// Только открытые примеры автора и искусственные ряды. Ученик, задания, ответы и ключи не участвуют.
const fs=require('node:fs'),path=require('node:path'),L=require('../../../../screener/core/lesson1.js'),{Whole,deep}=require('../source/variants.js'),{separate}=require(path.resolve(process.argv[2])),[P,Q,R]=process.argv.slice(3).map(f=>JSON.parse(fs.readFileSync(f))),T=Date.parse;
const cut=(r,a,b)=>r.filter(x=>x[0]>=T(a)&&x[0]<=T(b)),ex=[['BTC 30м',cut(Q['02.4 рост'],P['02.4 рост'].начало,P['02.4 рост'].конец)],['BTC 6ч',cut(Q['02.5 рост'],P['02.5 рост'].начало,P['02.5 рост'].конец)],['BTC 8ч',cut(Q['02.5 снижение'],P['02.5 снижение'].начало,P['02.5 снижение'].конец)],['SUI 4ч',cut(R.SUI4h,'2024-09-01','2025-01-13T08:00Z')],['BTC 1Д',cut(R.BTC,'2020-09-01','2021-05-18')]];
const day=(r,k)=>new Date(r[k][0]).toISOString().slice(5,16).replace('T',' ');
// Третье тело за уровнем, считая со свечи after+1.
const third=(r,level,s,after,until)=>{let n=0;for(let k=after+1;k<=until;k++){const o=r[k][1],c=r[k][4];if(o!==c&&Math.max(s*(o-level),s*(c-level))>0&&++n===3)return k}return null};
const S={событий:0,конфликтов:0,'линия не от своей точки после правки':0,'раньше при линии от начала отката':0,'метка на графике не та, что конец хода':0,'признана позже события':0};
function check(rows,C,print){
 const c=new (separate(C))();rows.forEach(r=>c.add(r));
 for(const e of c.log){if(e.kind!=='продолжение')continue;S.событий++;const s=e.side,col=s>0?2:3;
  if(rows[e.from][col]!==e.line)S['линия не от своей точки после правки']++;
  if(!e.anchorConflict)continue;S.конфликтов++;
  const at=k=>c.log.find(x=>x.kind==='точка'&&x.k===k&&x.at<=e.at)?.at,first=at(e.legEnd),moved=at(e.from),other=third(rows,rows[e.legEnd][col],s,first,e.at);
  if(first==null||first>e.at)S['признана позже события']++;
  if(other!==e.at)S['раньше при линии от начала отката']++;
  const mark=L.standing(c.log.slice(0,c.log.indexOf(e))).filter(x=>x.kind==='точка').at(-1);if(mark.k!==e.legEnd)S['метка на графике не та, что конец хода']++;
  if(print)print(`начало отката ${day(rows,e.legEnd)} (${rows[e.legEnd][col]}), признано ${day(rows,first)} | линия от ${day(rows,e.from)} (${e.line}), признано ${day(rows,moved)} | HL/LH ${day(rows,e.k)} | CONF ${day(rows,e.at)}, по другой линии был бы ${other==null?'-':day(rows,other)}`);
 }
}
for(const [n,rows] of ex)for(const [v,C] of [['№1376',Whole],['№1376 + 0,5',deep(.5)]])check(rows,C,t=>console.log(n,v,'|',t));
console.log('примеры автора, без зеркал и повторов порогов:',JSON.stringify(S));for(const k in S)S[k]=0;
let seed=11;const rnd=()=>(seed=seed*48271%2147483647)/2147483647;
for(let j=0;j<400;j++){let p=1000;const rows=Array.from({length:400},(_,i)=>{const o=p,c=p=Math.max(50,o+Math.round((rnd()-.5)*24));return [i,o,Math.max(o,c)+Math.round(rnd()*12),Math.max(1,Math.min(o,c)-Math.round(rnd()*12)),c]});check(rows,j%2?Whole:deep(.5))}
console.log('искусственные ряды, 400 по 400 свечей:',JSON.stringify(S));
