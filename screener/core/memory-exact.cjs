'use strict';
// node memory-exact.cjs ПАПКА_ДО_УСКОРЕНИЯ. Только вымышленные случаи, полный журнал на смешанных банках.
const A=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),hash=require('node:crypto').createHash('sha256');
const original=path.resolve(process.argv[2],'memory.js');
A.equal(hash.update(fs.readFileSync(original)).digest('hex'),'d50692965ae53637385bf9a87ec10a0f934ea7a2be2fc29548d162c96c3e9a9c');
const ref=require(original),next=require('./memory.js'),{random}=require('./backtest.js');
const H=36e5,DAY=24*H,start=Date.UTC(2000,0,3);
let short=0,full=0,fields=0,causes=0;
function exact(x,y){
 A.deepStrictEqual(x,y);
 const bits=Buffer.alloc(16);
 function walk(a,b){
  if(typeof a==='number'){
   bits.writeDoubleLE(a);bits.writeDoubleLE(b,8);
   A.equal(bits.readBigUInt64LE(),bits.readBigUInt64LE(8));fields++;
  }else if(a&&typeof a==='object'){
   if(a.fate)causes+=Object.keys(a.fate).length;
   for(const key of Object.keys(a))walk(a[key],b[key]);
  }
 }
 walk(x,y);
}
for(const n of [2000,6000,12000]){
 const rng=random(341),list=Array.from({length:n},(_,i)=>{
  const opened=start+Math.floor(10*365*24*i/n)*H;
  return {id:'L '+opened,symbol:'L',d:1,opened,closed:opened+H,r:rng()*3-1,x:[rng(),rng(),rng(),rng()]};
 });
 exact(ref.shadows(list),next.shadows(list));short+=n;
 exact(ref.pack(list,['L'],list.at(-1).closed),next.pack(list,['L'],list.at(-1).closed));
 const a=ref.store(list),b=next.store(list);
 for(let i=0;i<10;i++){
  const q=list[Math.floor(n*(i+1)/10)-1];
  exact(ref.recall(a,q,true),next.recall(b,q,true));full++;
 }
}
for(const scale of [1,1e-200,1e200,0])for(const seed of [7,541]){
 const rng=random(seed),list=[];
 for(let i=0;i<240;i++){
  const opened=start+Math.floor(i/2)*4*DAY;
  const x=i%23===0?null:i%17===0?list.at(-1).x:[rng(),rng(),rng(),scale*rng()];
  list.push({id:'case '+i,opened,closed:opened+1+Math.floor(rng()*12*DAY),r:i%11?rng()*3-1:null,x});
 }
 list.reverse();
 exact(ref.shadows(list),next.shadows(list));short+=list.length;
 exact(ref.shadows(list,true),next.shadows(list,true));full+=list.length;
}
// В каждой координате есть разброс, расстояние от вопроса до первого случая ровно 1.
const bank=Array.from({length:30},(_,i)=>({id:'boundary '+i,opened:start+8*i*DAY,closed:start+8*i*DAY+H,r:1,x:[i<15?1:-1,i,2*i,3*i]}));
for(const delta of [0,Number.EPSILON,-Number.EPSILON]){
 const q={id:'ask',opened:start+250*DAY,x:[delta,0,0,0]};
 const a=ref.recall(ref.store(bank),q,true),b=next.recall(next.store(bank),q,true);
 A.equal(a.fate['boundary 0'],delta<0?'far':'chosen');
 exact(a,b);full++;
}
console.log({short,full,fields,causes});
