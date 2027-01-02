'use strict';
// Опора на CONF 15.06 должна быть одинаковой, видит ли счёт свечи после неё или нет.
const assert=require('node:assert/strict'),{V,sets}=require('./lh.js'),[,rows]=sets.find(s=>s[0].startsWith('02.5 снижение')),at=rows.findIndex(r=>r[0]===Date.parse('2023-06-15T08:00Z'));
for(const [n,C] of Object.entries(V)){const f=r=>{const c=new C();r.forEach(x=>c.add(x));return c.log.filter(e=>e.at<=at).map(e=>[e.kind,e.at,e.k,e.price,e.line]);};assert.deepEqual(f(rows),f(rows.slice(0,at+1)),n);}
console.log('без будущих свечей: прочтений',Object.keys(V).length,', все опоры те же');
