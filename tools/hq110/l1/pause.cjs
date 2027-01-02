// Контроль счётчика на известной схеме. Не запускает ученика, интерфейс или проверку знаний.
'use strict';
const {readFileSync}=require('node:fs'), {createHash}=require('node:crypto');
const assert=require('node:assert/strict'), file=require('node:path').resolve(process.argv[2]);
const hash=createHash('sha256').update(readFileSync(file)).digest('hex');
assert.equal(hash,'a185b516d51c4be67aa5e5e65c36ea9de4cf1e73c703fa396e7b2605e1ecb340');
const {Count}=require(file);
// Получаем класс линии через штатное появление первого уровня. Цены условные.
const c=new Count();
[[99,100],[100,98],[98,96],[96,94]].forEach(([o,k],i)=>c.add([i,o,Math.max(o,k)+1,Math.min(o,k)-1,k]));
assert.equal(c.guard.price,101);
const Line=c.guard.constructor;
const up=[97,102], back=[102,97], low=[97,93], touch=[96,100], flat=[101,101], wait=[95,96];
const cases=[
  ['2+1',[up,back,low,wait,up],[0,1,4]],
  ['2+пауза',[up,back,low,wait],[0,1]],
  ['1+2',[up,wait,up,back],[0,2,3]],
  ['пустое тело и касание',[up,back,touch,flat],[0,1]],
  ['одно тело',[up],[0]],
  ['полностью за линией',[[101,103],[103,102],[102,104]],[0,1,2]]
];
function run(T) {
 let checks=0;
 for(const [title,seq,hits] of cases) for(const side of [1,-1]){
   const line=new T(100,0,0,side);
   seq.forEach(([o,k],i)=>{
     const event=line.feed(100+side*(o-100),100+side*(k-100),i);
     assert.equal(event,i===hits[2],title);
     assert.deepEqual(line.hit,hits.filter(n=>n<=i),title);
     checks++;
   });
 }
 return checks;
}
console.log(process.version,hash,run(Line),'prefixes, 6 cases, two directions');
class Reset extends Line {
 feed(o,k,i){const n=this.hit.length;const event=super.feed(o,k,i);if(this.hit.length===n){this.hit=[];this.bodies=0;}return event;}
}
class CloseOnly extends Line {
 feed(o,k,i){if(this.side*(k-this.price)<=0)return false;return super.feed(o,k,i);}
}
for(const C of [Reset,CloseOnly]){
 assert.throws(()=>run(C),e=>e.code==='ERR_ASSERTION'&&e.message.includes('2+1'));
 console.log(C.name,'detected by 2+1');
}
