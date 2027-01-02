'use strict';
// node run.js ряды.json — одно известное BTC 04–06.2023 на 4/6/8/12 ч. Условия в plan.md.
const fs=require('node:fs'),assert=require('node:assert/strict'),{Whole,deep}=require('../source/variants.js'),R=JSON.parse(fs.readFileSync(process.argv[2])),T=s=>Date.parse('2023-'+s+'Z');
const F=t=>t==null?'нет':new Date(t).toISOString().slice(5,16).replace(/(\d+)-(\d+)T/,'$2.$1 '),$=p=>p==null?'нет':(p/10).toFixed(1),END=T('06-24T00:00');
const V={'рабочее':class extends Whole{},'любые три':class extends Whole{constructor(){super({any:true})}},'плюс откат 0,5':deep(.5)};
const cut=(n,from)=>R[n].filter(r=>r[0]>=T(from)&&r[0]+n*36e5<=END);
function run(C,rows){const c=new C();rows.forEach(r=>c.add(r));return c}
function read(c,rows,n){
 const t=k=>rows[k][0],cl=k=>t(k)+n*36e5,L=c.log;
 const conf=L.filter(e=>e.kind==='продолжение'&&e.side===-1&&t(e.at)>=T('06-10T00:00')&&t(e.at)<T('06-20T00:00'))[0];
 const pts=L.filter(e=>e.kind==='точка'&&e.side===-1&&t(e.k)>=T('06-05T00:00')&&t(e.k)<T('06-14T00:00')),bos=L.find(e=>e.kind==='слом'&&e.side===-1&&t(e.at)>=T('06-10T00:00'));
 return {conf,pts,bos,t,cl};
}
// Встречные от минимума 6.06 до следующего минимума, который ниже: строго «каждая дальше», любые, серия строгая.
function opp(rows,k){let i=k,last=null,ch=0,best=0,any=0,seq=[];for(;i<rows.length&&(i===k||rows[i][3]>rows[k][3]);i++){const [t,o,,,c]=rows[i];if(c<=o)continue;any++;ch=last===null||c>last?ch+1:1;last=c;best=Math.max(best,ch);if(seq.length<5)seq.push(F(t)+' '+$(c))}return {any,best,seq,stop:i<rows.length?i:null}}
// Три тела за линией вверх, свечи открыты не раньше закрытия CONF.
const three=(rows,line,at)=>{const h=[];for(let i=at+1;i<rows.length&&h.length<3;i++)if(Math.max(rows[i][1],rows[i][4])>line)h.push(i);return h.length===3?h[2]:null};
const main={};
for(const from of ['04-11T00:00','04-01T00:00','01-01T00:00']){
 console.log('\n## начало '+F(T(from))+(from==='04-11T00:00'?' — основное':' — проверка начала'));
 for(const n of [4,6,8,12]){
  const rows=cut(n,from);
  const a=rows.findIndex(r=>r[0]>=T('06-05T00:00')),z=rows.findIndex(r=>r[0]>=T('06-08T00:00'));let k=a;for(let j=a;j<z;j++)if(rows[j][3]<rows[k][3])k=j;
  const o=opp(rows,k),same=rows.slice(a,z).filter(r=>r[3]===rows[k][3]).length;
  if(from==='04-11T00:00')console.log(`\n${n} ч · свечей ${rows.length} · минимум 5–7.06 ${$(rows[k][3])}, свеча ${F(rows[k][0])}${same>1?', РАВНЫЕ '+same:''} · встречных до нового минимума: любых ${o.any}, подряд «каждая дальше» ${o.best} · новый минимум ${o.stop==null?'нет':$(rows[o.stop][3])+', свеча '+F(rows[o.stop][0])}\n   первые: ${o.seq.join('; ')}`);
  for(const [name,C] of Object.entries(V)){
   const c=run(C,rows),{conf,pts,bos,t,cl}=read(c,rows,n);
   const line=`${n} ч ${name} | точки июня ${pts.map(p=>$(p.price)+' от '+F(t(p.k))+' изв. '+F(cl(p.at))).join(', ')||'нет'} | CONF ${conf?F(cl(conf.at))+' по '+$(conf.line)+', LH '+$(conf.price)+' от '+F(t(conf.k))+(conf.one?'':' РАВНЫЕ'):'нет'} | BOS ${bos?F(cl(bos.at))+' по '+$(bos.line):'нет'}`;
   if(from==='04-11T00:00'){main[n+name]=line;console.log(line)}else console.log(n+' ч '+name+': '+(line===main[n+name]?'всё то же':'ИНАЧЕ '+line));
   if(conf)for(const e of [conf,bos].filter(Boolean)){const p=run(C,rows.slice(0,e.at+1)).log.filter(x=>x.at<=e.at),q=c.log.filter(x=>x.at<=e.at);assert.deepEqual(p.map(x=>[x.kind,x.at,x.k,x.price,x.line]),q.map(x=>[x.kind,x.at,x.k,x.price,x.line]))}
   if(from==='04-11T00:00'&&name==='рабочее'&&conf){
    const b=[273944,264305].map(l=>three(rows,l,conf.at));
    console.log(`   контроль, LH подставлена: 27394.4 → BOS ${F(b[0]&&cl(b[0]))}; 26430.5 → BOS ${F(b[1]&&cl(b[1]))}; CONF раньше и от LH не зависит`);
    const low=(l)=>{const h=[];for(let i=k+1;i<rows.length&&h.length<3;i++)if(Math.min(rows[i][1],rows[i][4])<l)h.push(i);return h.length===3?F(cl(h[2])):'нет'};
    console.log(`   CONF прямо по телам: линия 25321.6 → ${low(253216)}; 25300.0 → ${low(253000)}`);
   }
  }
 }
}
console.log('\nбез будущих свечей: все CONF и BOS те же');
