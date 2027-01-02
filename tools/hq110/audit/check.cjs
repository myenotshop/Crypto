'use strict';
// Только чистые функции расчёта соседства, статистики и преобразования чисел.
// Без загрузки исходных модулей в Node, обращения к сети, сервисам, свечам и заданиям.
const fs=require('node:fs'),assert=require('node:assert/strict');
const lines=(file,a,b)=>fs.readFileSync(__dirname+'/'+file,'utf8').split('\n').slice(a-1,b).join('\n');
const mem=(a,b)=>lines('r_memory.js',a,b),gen=(a,b)=>lines('r_memory.cjs',a,b);
const Memory=Function('"use strict";\n'+mem(5,5)+'\n'+mem(15,57)+'\nreturn {week,store,recall,LEAST,NEAR,OLD,LIMIT,WEEKS}')();
const shadows=Function('Memory','"use strict";\n'+gen(18,52)+'\nreturn shadows')(Memory);
const pack=Function('keep','symbols','"use strict"; return '+gen(114,114).trim().split('cases:')[1].replace(/};$/,''));
const unpack=Function('Memory','D','HOUR','"use strict";\n'+lines('r_memory-view.js',15,15)+'\nreturn list');
const DAY=86400000,HOUR=3600000,WEEK=7*DAY,now=Date.UTC(2025,1,3);
const q={id:'question',opened:now,x:[0,0,0,0],r:null,closed:null};
function mk(i,a,r){const opened=now-(42-i)*WEEK;return {symbol:'S',d:1,id:'S '+opened,opened,closed:opened+HOUR,x:[a,0,0,0],r};}
function check(label,rows,query=q){
  const base=Memory.store(rows),fast=shadows([...rows,query]).at(-1),plain=Memory.recall(base,query);
  const D={symbols:['S'],cases:pack(rows,['S'])},screen=Memory.recall(unpack(Memory,D,HOUR),query);
  const summary=x=>({answer:x.answer,weeks:x.weeks,mean:x.value==null?null:+x.value.toFixed(8),copies:x.left?.copy,old:x.left?.old});
  console.log(label,JSON.stringify({evaluation:summary(fast),full:summary(plain),screen:summary(screen)}));
  return [fast.answer,plain.answer,screen.answer];
}
const twins=Array.from({length:40},(_,i)=>i<20?
  mk(i,(i%10+1)*1e-6+(i<10?1e-7:2e-7),i<10?-1.1:1.8):
  mk(i,(i%2===0?1:-1)*(1+(i-20)*.001),-1.1));
assert.deepEqual(check('six decimals',twins),['yes','yes','no']);
const distinct=twins.map((c,i)=>i<20?mk(i,(i+1)*1e-4,c.r):c);
assert.deepEqual(check('control',distinct),['yes','yes','yes']);
const tiny=distinct.map((c,i)=>i<20?mk(i,(i+1)*1e-8,c.r):mk(i,c.x[0]*1e-6,c.r));
assert.deepEqual(check('tiny variance',tiny),['unknown','yes','unknown']);
const aged=Memory.recall(Memory.store(distinct),{...q,opened:now+365*DAY});
assert.equal(aged.answer,'unknown');assert.equal(aged.left.old,40);
console.log('expired',aged.answer,aged.left.old);
// Контрпример без близких копий. Все признаки остаются различными.
const rounded=distinct.map((c,i)=>({...c,r:i<8?1.8004:-1.2}));
assert.deepEqual(check('rounding R only',rounded),['yes','yes','no']);
