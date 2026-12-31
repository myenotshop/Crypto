'use strict';
// PRICES=ПАПКА node breaks83.cjs — нарочные поломки trade83.js, каждая должна уронить проверки. Около минуты.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{spawn}=require('node:child_process');
const text=fs.readFileSync(path.join(__dirname,'trade83.js'),'utf8').replace("path.join(__dirname,'../../../screener/core')",JSON.stringify(path.join(__dirname,'../../../screener/core')));
const list=[
 ['старший виден раньше закрытия',"Market.next(old[k+1][0],of)<=now","old[k+1][0]<=now"],
 ['старший виден на свечу позже',"Market.next(old[k+1][0],of)<=now","Market.next(old[k+1][0],of)<now"],
 ['сторона слома перевёрнута',"d:cut?-e.side:e.side","d:e.side"],
 ['сторона продолжения перевёрнута',"d:cut?-e.side:e.side","d:-e.side"],
 ['«жду» не мешает входить',"along:(s,d)=>s===d","along:(s,d)=>s!==-d"],
 ['вход против старшего',"along:(s,d)=>s===d","along:(s,d)=>s===-d"],
 ['спорное место не мешает',"const fine=e.clear&&","const fine="],
 ['спорное не помечается',"clear:enot.main.sure&&!s.doubt.length","clear:true"],
 ['стоп за линией слома, а не за краем',"p=cut?e.base:e","p=cut?{k:e.from,price:e.line}:e"],
 ['стоп за линией продолжения',"p=cut?e.base:e","p=cut?e.base:{k:e.from,price:e.line}"],
 ['решение на свечу раньше',"at.set(e.i,","at.set(e.i-1,"],
 ['виды входа перепутаны',"if(e.kind!==v.kind)continue","if(e.kind===v.kind)continue"],
 ['день сдвинут от полуночи',"r[0]%DAY===0","r[0]%DAY===900000"],
 ['незакрытый день',"i+96<=rows.length;i+=96","i<rows.length;i+=96"],
 ['результат без расходов',"nets=exits.map(e=>e.netR)","nets=exits.map(e=>e.r)"]];
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'e83-'));let caught=0;
const one=async([name,from,to],n)=>{
 if(text.split(from).length!==2)throw Error('Нет места для поломки: '+name);
 const file=path.join(dir,n+'.js');fs.writeFileSync(file,text.replace(from,()=>to));
 const code=await new Promise(ok=>spawn(process.execPath,['--test','test83.js'],{cwd:__dirname,env:{...process.env,MODULE83:file,MARKETS:'0',QUICK:'1'},stdio:'ignore'}).on('close',ok));
 return code!==0;
};
(async()=>{
 // Без поломки тесты обязаны проходить, иначе «поймано» ничего не значит.
 if(await one(['без поломки','// Э83','// Э83'],'clean'))throw Error('Тесты падают и без поломки. PRICES задан?');
 const queue=list.map((x,n)=>[x,n]);
 await Promise.all([1,2,3,4].map(async()=>{for(let j;j=queue.shift();){const hit=await one(...j);caught+=hit;console.log((hit?'поймана    ':'ПРОПУЩЕНА  ')+j[0][0])}}));
 fs.rmSync(dir,{recursive:true});console.log(`поймано ${caught} из ${list.length}`);process.exitCode=caught===list.length?0:1;
})();
