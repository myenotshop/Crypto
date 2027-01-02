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
// Сверяем четыре поля: вид, время события, цена действующей линии, время её доступности.
const tmp=require('node:path').join(require('node:os').tmpdir(),'lines-'+process.pid+'.json');
execFileSync('python3',['-B',__dirname+'/lines.py',...process.argv.slice(3,6),tmp]);const want=JSON.parse(fs.readFileSync(tmp));fs.unlinkSync(tmp);
console.log('\nКонтроль lines.py отдельным счётом: вид, событие, цена линии, доступна с. Слева №1376, справа он же с резким откатом 0,5');
const sum=[0,0];let all=0;
for(const [n,rows] of sets){
 const tf=rows[1][0]-rows[0][0],C=[Whole,deep(.5)].map(B=>{
  const c=new (tracked(B,false))(),got=[];let guard=null;
  for(const r of rows){const g=c.guard,m=c.log.length;c.add(r);if(c.log.length===m)continue;const e=c.log.at(-1);
   if(e.kind==='продолжение')got.push(['CONF',r[0]+tf,e.line,rows[e.crossed.known][0]+tf]);
   if(e.kind==='слом')got.push(['BOS',r[0]+tf,e.line,rows[g.since][0]+tf]);}
  return got;});
 for(const w of want[n]){all++;
  const cmp=C.map((got,j)=>{const g=got.find(g=>g[0]===w.вид&&g[1]===w.событие);if(!g)return 'события нет';const bad=[g[2]!==w.цена&&'цена '+g[2]/S(n),g[3]!==w.доступна&&'доступна '+F(g[3])].filter(Boolean);if(!bad.length)sum[j]++;return bad.join(', ')||'да';});
  console.log(n,w.вид,'автор',w.автор/S(n),'| линия',w.цена/S(n),'с',F(w.доступна),'событие',F(w.событие),'|',cmp.join(' / '));}
}
console.log('все четыре поля:',sum.map(x=>x+' из '+all).join(' / '));
function S(n){return n==='лекция'?100:10}
