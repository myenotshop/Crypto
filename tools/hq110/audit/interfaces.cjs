'use strict';
// Выделенные функции проверки входных данных и показа статуса.
// Не запускает службу, график, движок сделок или алгоритм Л1.
const fs=require('node:fs'),assert=require('node:assert/strict');
const lines=(file,a,b)=>fs.readFileSync(__dirname+'/'+file,'utf8').split('\n').slice(a-1,b).join('\n');
assert.equal(lines('l_market.js',1,200),lines('r_market.js',1,200));
const M=Function('"use strict";\n'+lines('r_market.js',5,34)+'\nreturn {parse,next}')();
const H=3600000,T=H*1.5;
const bar=i=>[i*H,100,101,99,100,1,(i+1)*H-1,100,3];
for(const n of [2,4]){
 const raw=Array.from({length:n},(_,i)=>bar(i));
 const got=M.parse(raw,'1h',T);
 const later=got.closed.filter(x=>M.next(x[0],'1h')>T);
 console.log({rows:n,nowHours:T/H,closedStartingAtHours:got.closed.map(x=>x[0]/H),open:got.open[0]/H,futureClosed:later.length});
 assert.equal(later.length,n===2?0:2);
}
const fromTrade=(a,b)=>lines('r_trade.js',a,b);
const {base,amount,enough}=Function('"use strict";\n'+[fromTrade(6,6),fromTrade(32,32),fromTrade(53,54),'return {base,amount,enough}'].join('\n'))();
const holding=Function('s','price','Trade','"use strict";\n'+lines('r_keeper.js',252,257)+'\nreturn now()');
const capital=10,decision=100,stop=99,plan={bar:H,stop,d:1};
for(const open of [100,101.5]){
 const show=holding({trade:{plan,pos:null,equity:capital}},[H,open,open,open,open],{base});
 const proposed=amount(capital,decision,stop,base)*decision,actual=amount(capital,open,stop,base)*open;
 console.log({proposed,actual,eligible:enough(capital,open,stop,base),status:show});
 assert.ok(enough(capital,decision,stop,base)); assert.ok(show);
 assert.equal(enough(capital,open,stop,base),open===100);
}
