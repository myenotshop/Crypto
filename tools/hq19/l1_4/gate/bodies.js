'use strict';
// node bodies.js СВЕЧИ.json SUI_BTC.json — сколько тел вышло за прежнюю точку автора до его новой точки. Тело: часть между O и C строго за уровнем, А1.
const fs=require('node:fs'),[Q,R]=process.argv.slice(2).map(f=>JSON.parse(fs.readFileSync(f))),T=Date.parse;
const S={bt30:[Q['02.4 рост'],10],bt8:[Q['02.5 снижение'],10],bt6:[Q['02.5 рост'],10],sui:[R.SUI4h,10000],btd:[R.BTC,100]};
const iso=t=>new Date(t).toISOString().slice(0,16);
function look(name,key,level,side,from,to){
 const [rows,u]=S[key],L=Math.round(level*u),x=rows.filter(r=>r[0]>T(from)&&r[0]<=T(to));
 const body=x.filter(r=>r[1]!==r[4]&&Math.max(side*(r[1]-L),side*(r[4]-L))>0),wick=x.filter(r=>side*(side>0?r[2]:r[3])>side*L),close=x.filter(r=>side*(r[4]-L)>0);
 console.log(name,'| уровень',level,'| свечей за уровнем хотя бы тенью',wick.length,'· телом',body.length,'· закрытием',close.length,'|',(body.length?body:wick).slice(0,4).map(r=>iso(r[0])+' O'+r[1]/u+' H'+r[2]/u+' L'+r[3]/u+' C'+r[4]/u).join('; '));
}
look('HL 28618,3 под HL 28660','bt30',28660,-1,'2023-05-04T13:30Z','2023-05-05T17:30Z');
look('HH 29551 над HH 29380','bt30',29380,1,'2023-05-04T10:30Z','2023-05-05T12:30Z');
look('CONF после HL 28618,3 над 29551','bt30',29551,1,'2023-05-05T02:00Z','2023-05-06T13:00Z');
look('LL 25321,6, укол 10.06, 8ч','bt8',25321.6,-1,'2023-06-06T08:00Z','2023-06-14T08:00Z');
look('CONF от LL 25321,6, 8ч','bt8',25321.6,-1,'2023-06-06T08:00Z','2023-06-15T16:00Z');
look('BOS автора от LH 27394,4, 8ч','bt8',27394.4,1,'2023-06-07T00:00Z','2023-06-22T08:00Z');
look('BOS Енота от LH 26430,5, 8ч','bt8',26430.5,1,'2023-06-15T08:00Z','2023-06-18T00:00Z');
look('SUI: 4,8796 → 4,9591','sui',4.8796,1,'2024-12-12T08:00Z','2024-12-16T00:00Z');
look('SUI: 4,9272 → 4,9591','sui',4.9272,1,'2024-12-13T12:00Z','2024-12-16T00:00Z');
look('Лекция: LL 25.04, укол до 13.05','btd',46930.43,-1,'2021-04-25T00:00Z','2021-05-13T00:00Z');
