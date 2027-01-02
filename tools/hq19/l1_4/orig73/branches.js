'use strict';
// node branches.js ПАПКА_RESOLVE points.json СВЕЧИ.json SUI_BTC.json — 1) ветви BTC 30 м, где они различаются; 2) контроль lines.py событиями отдельного счёта.
const fs=require('node:fs'),{execFileSync}=require('node:child_process'),{AllPaths}=require(process.argv[2]+'/allpaths.js'),{tracked}=require(process.argv[2]+'/paths.js'),{Whole,deep}=require('../source/variants.js');
const [P,Q,R]=process.argv.slice(3,6).map(f=>JSON.parse(fs.readFileSync(f))),T=Date.parse,F=t=>new Date(t).toISOString().slice(5,16).replace('T',' ');
{
 const rows=Q['02.4 рост'].filter(r=>r[0]>=T(P['02.4 рост'].начало)),tf=rows[1][0]-rows[0][0],p=new AllPaths(Whole,1024,true);let last='',shown=false;
 console.log('BTC 30 м, счёт с начала рисунка, время событий по закрытию, время точек по началу свечи. Ветвь: линия CONF×тел за ней | линия BOS×тел');
 for(const [i,r] of rows.entries()){
  const a=p.add(r);if(a.answer||r[0]<T('2023-05-04T12:00Z'))continue;
  const f=c=>(c.lead?c.lead.price/10+'×'+c.lead.hit.length:'нет')+' | '+(c.guard?c.guard.price/10+'×'+c.guard.hit.length:'нет');
  const s=[...new Set(p.states.map(f))],e=(a.events||[]).filter(Boolean).map(e=>e.kind+' '+(e.k==null?'':F(rows[e.k][0])+' '+e.price/10)+(e.line?' по линии '+e.line/10+(e.end?', конец хода '+e.end.price/10:''):'')),t=s.join('  ||  ');
  if(t!==last||e.length)console.log(F(r[0]+tf),'·',t,e.length?'· '+e.join('; '):'',s.length===1&&p.states.length>1?'· линии одинаковы, различается только история':'',a.converged?'· СОШЛОСЬ ПОЛНОСТЬЮ':'');
  if(F(r[0]+tf)==='05-05 18:00')for(const c of p.states){const g=c.legs.at(-1),e=c.log.at(-1);console.log('     история ветви: ход',g.begin.price/10,'→',g.end.price/10,'откат',g.pull.price/10,'линия слома известна с',F(rows[c.guard.since][0]+tf))}
  last=t;if(a.converged)break;
 }
}
const sets=Object.entries(P).map(([n,p])=>[n,Q[n].filter(r=>r[0]>=T(p.начало)&&r[0]<=T(p.конец))]);
sets.push(['лекция',R.BTC.filter(r=>r[0]>=T('2021-01-01')&&r[0]<=T('2021-05-17'))]);
const txt=execFileSync('python3',['-B','lines.py',...process.argv.slice(3,6)],{cwd:__dirname,encoding:'utf8'}).split('## ').slice(1);
console.log('\nКонтроль: событие из lines.py есть в отдельном счёте (№1376 и он же с резким откатом 0,5)');
for(const [n,rows] of sets){
 const tf=rows[1][0]-rows[0][0],block=txt.find(t=>t.startsWith(n)),want=[...block.matchAll(/^ (CONF|BOS) от \S+ (\S+ \S+) (\S+) .*?(СОБЫТИЕ тогда же|СОБЫТИЕ (\S+ \S+)|событие по ней (\S+ \S+))/gm)].map(m=>[m[1],m[3],m[5]||m[6]||m[0].match(/пересечение этой линии (\S+ \S+)/)[1]]);
 const C=[Whole,deep(.5)].map(B=>{const c=new (tracked(B,false))();rows.forEach(r=>c.add(r));return new Set(c.log.filter(e=>e.line).map(e=>(e.kind==='слом'?'BOS':'CONF')+' '+F(rows[e.at][0]+tf).replace(/(\d+)-(\d+)/,'$2.$1')))});
 console.log(n,want.map(([k,line,t])=>k+' '+line+' '+t+' '+C.map(s=>s.has(k+' '+t)?'да':'нет').join('/')).join(' ; '));
}
