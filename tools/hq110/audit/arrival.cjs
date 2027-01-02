'use strict';
const assert=require('node:assert/strict'),path=require('node:path');
const H=3600000,t=1.5*H,rows=[0,1,2,3].map(i=>[i*H,100,101,99,100,1,(i+1)*H-1,100,3]);
async function tryFeed(dir,strict){
 const source=require(path.resolve(dir,'source.js'));
 const service=source.make(async q=>q==='time'?{serverTime:t}:rows,{local:()=>t});
 if(strict)await assert.rejects(service.pull('TEST','1h',0),/Повторить/);
 else{
   const d=await service.pull('TEST','1h',0);
   assert.deepEqual(d.closed.map(r=>r[0]),[0,H,2*H]);
 }
}
tryFeed(process.argv[2],false).then(()=>tryFeed(process.argv[3],true)).then(()=>console.log('source.pull: baseline 2 future closes, candidate rejected')).catch(e=>{console.error(e);process.exitCode=1});
