'use strict';
// node allpaths_check.js ПАПКА_RESOLVE < cases.json — allpaths.js против случайных путей, собранных иначе: один счёт, решения принимаются на месте, без копий.
const fs=require('node:fs'),{Paths,tracked}=require(process.argv[2]+'/paths.js'),{AllPaths,key}=require(process.argv[2]+'/allpaths.js'),{Whole,deep}=require('../source/variants.js');
const J=JSON.stringify,gen=seed=>()=>(seed=seed*48271%2147483647)/2147483647;
const walk=(Base,coin,b3)=>class extends tracked(Base,false){
 look(i){const old=this.lead;super.look(i);if(old&&this.lead!==old&&coin())this.lead=old}
 reverse(i){
  super.reverse(i);const p=this.fork;this.fork=null;
  if(!p||!b3||!coin())return;
  this.base=p;this.bases=[p.price];this.start=p.k;
  Object.assign(this.guard,{price:p.price,k:p.k});
  Object.assign(this.log.at(-1),{base:{k:p.k,price:p.price}});
 }
};
const ev=c=>{const e=c.log.at(-1);return e&&e.at===c.bars.length-1?J([e.kind,e.side,e.k,e.price,e.line,e.hit]):null};
function one(rows,Base,S,seed,b3,n=12){
 const all=new AllPaths(Base,1024,b3),two=new Paths(Base),r1=gen(seed);
 const W=[()=>false,()=>true,...Array.from({length:n-2},()=>()=>r1()<.5)].map(f=>new (walk(Base,f,b3))());
 let was=false,bad=0;
 for(const [i,r] of rows.entries()){
  const a=all.add(r),b=two.add(r);S.свечей++;
  if(all.overflow){S.переполнений++;return}
  const keys=new Set(all.states.map(key));S.путей_макс=Math.max(S.путей_макс,keys.size);
  const seen=new Set();for(const w of W){w.add(r);const k=key(w);seen.add(k);
   if(!keys.has(k)){S.путь_потерян++;bad++}
   if(a.answer&&ev(w)!==(a.answer.event&&J(['kind','side','k','price','line','hit'].map(q=>a.answer.event[q]))))S.событие_не_то++;
  }
  if(a.answer&&(seen.size>1))S.ложное_совпало++;
  if(!a.answer)S.спорных++;
  if(was&&a.answer)S.ответ_на_свече_схождения++;
  was=keys.size>1;
  if(b.answer&&!a.answer)S.поймано_сверх_двух_линий++;
 }
}
const zero=()=>({свечей:0,спорных:0,путей_макс:0,переполнений:0,путь_потерян:0,событие_не_то:0,ложное_совпало:0,ответ_на_свече_схождения:0,поймано_сверх_двух_линий:0});
const opt=(B,o)=>class extends B{constructor(){super(o)}};
for(const b3 of [false,true]){
 let S=zero(),q=1;
 for(const [,rows] of JSON.parse(fs.readFileSync(process.argv[3])))for(const t of [0,4,5,6,7])for(const first of [false,true])for(const any of [false,true])one(rows,opt(t?deep(t/10):Whole,{first,any}),S,++q,b3);
 console.log('примеры, Б3',b3,J(S));
 S=zero();const rnd=gen(29);
 for(let j=0;j<400;j++){let p=1000;const rows=Array.from({length:400},(_,i)=>{const o=p,c=p=Math.max(50,o+Math.round((rnd()-.5)*24));return [i,o,Math.max(o,c)+Math.round(rnd()*12),Math.max(1,Math.min(o,c)-Math.round(rnd()*12)),c]});
  const B=j%2?Whole:deep(.5);one(rows,b3?opt(B,{first:!!(j&2),any:!!(j&4)}):B,S,++q,b3);
  if(!b3&&[44,109,124,140].includes(j)){const T=zero();one(rows,B,T,7,false);console.log('мой ряд',j,J(T))}
 }
 console.log('400 искусственных, Б3',b3,J(S));
}
// Б3 в рядах выше не возникает. Здесь только ряды, где он точно есть: YGG М15 из lesson1.b3.json и искусственные с длинными тенями.
{
 const raw=require('../../../../screener/core/lesson1.b3.json').свечи.map((r,i)=>[i,...r]),flip=rows=>rows.map(([t,o,h,l,c])=>[t,-o,-l,-h,-c]);
 const has=(rows,B)=>{const c=new B();let n=0;for(const r of rows){c.add(r);if(c.fork){n++;c.fork=null}}return n};
 const all=[raw,flip(raw)];let S=zero(),q=1,n=0;
 for(const rows of all)for(const t of [0,4,5,6,7])for(const first of [false,true])for(const any of [false,true]){const B=opt(t?deep(t/10):Whole,{first,any});if(has(rows,B))n++;one(rows,B,S,++q,true,16)}
 console.log('YGG и зеркало, прочтений со спором Б3',n,'из 40',J(S));
 S=zero();n=0;const rnd=gen(77);let forks=0;
 for(let j=0;j<6000&&n<100;j++){let p=3000;const rows=Array.from({length:400},(_,i)=>{const o=p,c=p=Math.max(50,o+Math.round((rnd()-.5)*40)),w=rnd()<.08?100:12;return [i,o,Math.max(o,c)+Math.round(rnd()*w),Math.max(1,Math.min(o,c)-Math.round(rnd()*w)),c]});
  const B=opt(j%2?Whole:deep(.5),{first:!!(j&2),any:!!(j&4)}),k=has(rows,B);if(!k)continue;n++;forks+=k;one(rows,B,S,++q,true,16)}
 console.log('искусственных рядов со спором Б3',n,'споров',forks,J(S));
}
