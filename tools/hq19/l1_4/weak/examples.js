'use strict';
// node examples.js ряды.json — по одному примеру на ловушку, первый по монете и времени. Исход не смотрится.
const fs=require('node:fs'),{events,big,masks}=require('./traps.js'),mean=v=>v.reduce((a,b)=>a+b,0)/v.length;
const want={
 'М2 пропускает слабые: все три тела меньше половины обычного':(f,x)=>mean(f.part)>=.5&&Math.max(...f.size)<.5,
 'М2 пропускает возврат: третья закрылась по старую сторону':(f,x)=>mean(f.part)>=.5&&f.lastIn,
 'М1 проходит из-за одной большой':(f,x)=>mean(f.size)>=1.25&&f.size.filter(v=>v<1).length>=2,
 'М6 говорит «не боковик», а по уроку был боковик':(f,x)=>f.eff>=.3&&x.quiet,
 'третье тело далеко от первого':(f,x)=>f.span>50,
 'все шесть «за», кроме того что третья закрылась обратно':(f,x)=>f.lastIn&&mean(f.size)>=1.25&&mean(f.part)>=.5&&mean(f.vol)>=1.5&&f.move>=1&&f.eff>=.3};
const left=new Map(Object.entries(want)),iso=t=>new Date(t*1000).toISOString().slice(0,16).replace('T',' ');
for(const [coin,rows] of JSON.parse(fs.readFileSync(process.argv[2]))){
 if(!left.size)break;
 for(const x of events(rows).out){const f=x.hit[0]>=200&&masks(rows,x);if(!f)continue;
  for(const [name,test] of left)if(test(f,x)){left.delete(name);
   console.log(name+'\n ',coin,iso(rows[x.i][0]),'UTC',x.bos?'BOS':'CONF',x.side>0?'вверх':'вниз','линия',x.price,'| тела к обычному',f.size.map(v=>v.toFixed(2)).join(' '),'| доля за линией',f.part.map(v=>v.toFixed(2)).join(' '),'| оборот',f.vol.map(v=>v.toFixed(2)).join(' '),'| импульс',f.move.toFixed(2),'| прямизна',f.eff.toFixed(2),'| между первым и третьим',f.span,'| O,C',f.three.map(r=>r[1]+'→'+r[4]).join(', '))}
 }
}
