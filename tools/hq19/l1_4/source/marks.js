'use strict';
// node marks.js свечи.json — точки автора на рисунках против Енота. Точки автора сняты с рисунков глазами: [x, цена вверх или вниз].
const fs=require('node:fs'),L=require('../../../../screener/core/lesson1.js'),D=JSON.parse(fs.readFileSync(process.argv[2]));
const AUTHOR={
 '02.4 рост':[['HL',73],['HH',196],['HL',368],['HH',543],['HL',570],['HH',680],['HL',777],['HH',877],['HL',983]],
 '02.4 снижение':[['LH',1135],['LL',1266],['LH',1287],['LL',1488],['LH',1689],['LL',1792],['LH',1799],['LL',1898]],
 '02.5 рост':[['HL',81],['HH',232],['HL',262],['HH',498],['HL',742],['HH',868],['HL',875],['HH',994]],
 '02.5 снижение':[['LH',1165],['LL',1293],['LH',1313],['LL',1508],['LH',1704],['LL',1804],['LH',1811],['LL',1911]]};
for(const [name,want] of Object.entries(AUTHOR)){
 const {x,rows}=D[name],near=(px,hi)=>{let b=-1;rows.forEach((r,i)=>{if(Math.abs(x[i]-px)<=7&&(b<0||(hi?r[2]>rows[b][2]:r[3]<rows[b][3])))b=i});return b};
 const e=new L.Enot();rows.forEach(r=>e.add(r));
 const log=L.standing(e.main.log),got=log.filter(q=>q.price!=null).map(q=>[L.role(q)||'начало',q.k,q.at]),mine=new Map(got.map(q=>[q[1]+(q[0][1]||''),q]));
 console.log('==',name,'свечей',rows.length);
 const k=want.map(([t,px])=>[t,near(px,t[1]==='H')]);
 console.log(' автор:',k.map(([t,i])=>{const q=got.find(q=>q[1]===i);return t+'@'+i+(q?' = '+q[0]+' (известно '+q[2]+')':' НЕТ')}).join('; '));
 console.log(' лишние у Енота:',got.filter(q=>!k.some(([,i])=>i===q[1])).map(q=>q[0]+'@'+q[1]+' (известно '+q[2]+')').join('; ')||'нет');
 console.log(' события:',log.filter(q=>q.line!=null).map(q=>(q.kind==='слом'?'BOS':'CONF')+' от '+q.from+', тела '+q.hit).join('; '));
 const s=e.say();console.log(' сейчас:',s.plain,s.why||'');
}
