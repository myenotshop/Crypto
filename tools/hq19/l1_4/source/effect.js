'use strict';
// node effect.js rows.json — сколько ответов Э82 заденет кандидат правила (низ по всему отрезку и резкий откат от половины хода). Ключи не читаются.
const fs=require('node:fs'),L=require('../../../../screener/core/lesson1.js'),{Whole,deep}=require('./variants.js');
const key=(c)=>[c.sure&&c.direction(),c.side,c.lead?.price,c.guard?.price].join(),S={};
const hit=(n,k,v=1)=>{(S[n]??={})[k]=(S[n][k]||0)+v};
for(const [id,q,rows] of JSON.parse(fs.readFileSync(process.argv[2])))for(const [n,C] of [['низ по всему отрезку',Whole],['и резкий откат от 0.5',deep(.5)]]){
 const a=new L.Count(),b=new C();let d=0,l=0;
 for(const r of rows){a.add(r);b.add(r);hit(n,'свечей');
  const x=a.sure?a.direction():0,y=b.sure?b.direction():0;if(x!==y)hit(n,'другое направление');if(x*y<0)hit(n,'противоположное направление');if(key(a)!==key(b))hit(n,'другая структура')}
 hit(n,'заданий');if(key(a)!==key(b))hit(n,'заданий с другой структурой в конце');if((a.sure?a.direction():0)!==(b.sure?b.direction():0))hit(n,'заданий с другим направлением в конце');
}
for(const [n,v] of Object.entries(S))console.log(n,v);
