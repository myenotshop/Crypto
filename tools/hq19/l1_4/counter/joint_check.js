'use strict';
// node joint_check.js ПАПКА_RESOLVE < joint.json — из чего складывается «held» в joint.js и хватает ли пяти порогов.
const fs=require('node:fs'),{AllPaths}=require(process.argv[2]+'/allpaths.js'),{Whole,deep}=require('../source/variants.js');
const J=JSON.stringify,TH=[0,4,5,6,7],MORE=[4.25,4.5,4.75,5.25,5.5,5.75,6.25,6.5,6.75],size=x=>new Set(x.map(a=>J(a))).size>1;
// Полей пять: сторона и направление, линии, последний ход, последнее событие.
function answer(c){
 const t=x=>x?[c.bars[x.k][0],x.price]:null,l=x=>x?[t(x),c.bars[x.since][0],x.hit.map(i=>c.bars[i][0])]:null,g=c.legs.at(-1),e=c.log.at(-1);
 return [[c.side,c.direction()],[l(c.lead),l(c.guard)],g&&[t(g.begin),t(g.end),t(g.pull)],e&&[e.kind,c.bars[e.at][0]]];
}
console.log('пример свечей | спорно всего | при одном старте: ранний, поздний | спорны сторона/направление: всего, ранний, поздний | поздний старт ещё не sure | только из-за последнего события | промежуточный порог даёт новый ответ, из них в «бесспорных» | слом со спором Б3');
for(const [name,rows,start] of JSON.parse(fs.readFileSync(0))){
 const sets=[];for(const from of [rows[0][0],start])for(const t of [...TH,...MORE])for(const first of [false,true])for(const any of [false,true]){
  const B=t?deep(t/10):Whole;sets.push({late:from===start,t,more:MORE.includes(t),from,p:new AllPaths(class extends B{constructor(){super({first,any})}},1024,true)});}
 const n={all:0,held:0,e:0,l:0,d:0,de:0,dl:0,young:0,ev:0,add:0,addClean:0,b3:0};
 for(const row of rows){
  const A=[];let pend=[false,false],young=false,b3=false;
  for(const s of sets){if(row[0]<s.from)continue;const r=s.p.add(row);if(row[0]<start)continue;
   if(s.more){for(const c of s.p.states)A.push({...s,a:answer(c)});continue}
   if(!r.answer||s.p.states.some(c=>c.guard?.short))pend[+s.late]=true;
   for(const c of s.p.states){A.push({...s,a:answer(c)});if(s.late&&!c.sure)young=true;if(c.guard?.short)b3=true}}
  if(row[0]<start)continue;n.all++;n.b3+=b3;
  const base=A.filter(x=>!x.more),by=(f,i)=>size(base.filter(f).map(x=>i==null?x.a:x.a[i])),e=x=>!x.late,l=x=>x.late,all=()=>true;
  const held=pend[0]||pend[1]||by(all);n.held+=held;n.e+=pend[0]||by(e);n.l+=pend[1]||by(l);n.d+=by(all,0);n.de+=by(e,0);n.dl+=by(l,0);n.young+=young;
  n.ev+=held&&!pend[0]&&!pend[1]&&!by(all,0)&&!by(all,1)&&!by(all,2);
  const have=new Set(base.map(x=>J(x.a))),nw=A.some(x=>x.more&&!have.has(J(x.a)));n.add+=nw;n.addClean+=nw&&!held;
 }
 console.log(name,n.all,'|',n.held,'|',n.e,n.l,'|',n.d,n.de,n.dl,'|',n.young,'|',n.ev,'|',n.add,n.addClean,'|',n.b3);
}
