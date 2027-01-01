'use strict';
// node mutate.cjs — нарочные поломки в отдельных копиях. Каждую должен поймать хотя бы один тест. Без поломки тесты обязаны пройти.
const fs=require('node:fs'),os=require('node:os'),path=require('node:path'),{spawn}=require('node:child_process');
const src=path.join(__dirname,'../../../screener'),L='lesson1.js',C='chart.js';
const list=[['без поломки'],
 [L,'спор забывается после продолжения','else if(this.paths.full||!this.paths.rest.every(same))out.push(PAST);',''],
 [L,'второй путь не заводится','if(s*price>s*old.price){this.guard.short=true;this.fork={...e,price};}','if(s*price>s*old.price)this.guard.short=true;'],
 [L,'второй путь по прежней цене','c.guard=new Line(p.price,p.k,i,this.guard.side)','c.guard=new Line(this.guard.price,p.k,i,this.guard.side)'],
 [L,'пути не сливаются','return !seen.has(k)&&seen.add(k);','return true;'],
 [C,'начало не запоминается','try{localStorage.setItem(FROM,','try{void(FROM,'],
 [C,'лишние свечи левее начала','rows=rows.filter(r=>r[0]>=want);',''],
 [C,'после сна история с нуля','const saved=since??starts()[name]','const saved=undefined'],
 [C,'о сдвиге начала молчим',"(lost?'. Прежнее начало слишком далеко, структура могла измениться':'')","''"],
 [C,'знаки по последним свечам','digits=Math.min(10,places(bars));','digits=Market.decimals(shown.rows);'],
 [C,'разрыв не назван',"why='раньше в свечах Binance разрыв';","why=' ';"],
 [C,'одна страница','while(!why&&rows[0][0]>want){','while(!why&&rows[0][0]>last){'],
 [C,'мало истории, а направление названо','const unsure=(s,short)=>short?','const unsure=(s,short)=>false?'],
 [C,'возврат третьей свечи не назван','back:side*(rows[hit[2]][4]-e.price)<=0','back:false'],
 [L,'счёт встречных не сбрасывается новым краем','x.k=j;x.chain=0;','x.k=j;'],
 [L,'номера трёх тел чужие','this.hit.push(i);','this.hit.push(i-1);']];
const run=(args,cwd)=>new Promise(ok=>{const p=spawn(process.execPath,args,{cwd});let s='';p.stdout.on('data',d=>s+=d);p.stderr.on('data',d=>s+=d);p.on('close',code=>ok([code,s]))});
async function one([file,name,from,to]){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-mut-'));
 try{
  for(const d of ['core','radar'])fs.cpSync(path.join(src,d),path.join(dir,d),{recursive:true});
  const core=path.join(dir,'core');
  if(name){const f=path.join(core,file),s=fs.readFileSync(f,'utf8');if(s.split(from).length!==2)throw Error('нет места: '+name);fs.writeFileSync(f,s.replace(from,()=>to))}
  await run(['build.cjs'],core);
  let [code]=await run(['--test','lesson1.test.js'],core);
  if(!code&&(file!==L||name.startsWith('номера')))[code]=await run(['--test','--test-name-pattern=перезапуск: тот|прежнее начало|старая точка|слабый пробой','page.test.cjs'],core);
  console.log((name||file)+': '+(code?'ПОЙМАНО':'прошло'));
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{const q=list.slice(+process.argv[2]||0,+process.argv[3]||99);await Promise.all([0,1].map(async()=>{while(q.length)await one(q.shift())}))})();
