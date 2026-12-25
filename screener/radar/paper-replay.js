'use strict';
// Run from directory with cut.json (UTC epoch ms), exchangeInfo.json and raw/<symbol>.json
// containing 480 consecutive USD-M klines ending immediately before cut. NO historical books.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const [R,P]=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'radar.js'),'utf8')+'\n[Radar,Paper]');
const cut=read('cut.json'), M=60000, names=R.coins(read('exchangeInfo.json'));
if(!names.length||!Number.isSafeInteger(cut)||cut%M)throw Error('bad universe or cutoff');
const rows=names.map(s=>{
 const raw=read('raw/'+s+'.json');
 if(raw.length!==480)throw Error('incomplete '+s);
 return [s,raw];
});
let state=P.fresh();
for(let i=95;i<=480;i++){
 const T=cut-(480-i)*M;
 const res=rows.map(([s,k])=>{
   const a=R.series(k.slice(i-95,i),T);
   if(!a)throw Error('broken '+s+' '+T);
   return [s,a];
 });
 state=P.step(state,{T,now:T,res},true);
}
const done=state.log.filter(x=>x.status==='closed');
function stats(a){
 const avg=k=>a.length?a.reduce((n,x)=>n+x[k],0)/a.length:null;
 return {n:a.length,wins:a.filter(x=>x.net>0).length,meanGross:avg('gross'),meanNet:avg('net')};
}
console.error(JSON.stringify({cut,universe:names.length,attempts:state.log.length,unique:new Set(done.map(x=>x.symbol)).size,
 all:stats(done),up:stats(done.filter(x=>x.side===1)),down:stats(done.filter(x=>x.side===-1)),last:state.log.at(-1).status}));
console.log(JSON.stringify(state));
