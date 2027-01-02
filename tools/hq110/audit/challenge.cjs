'use strict';
// New markets and new pause lengths, after the initial diagnostic was frozen.
const path=require('node:path'),assert=require('node:assert/strict');
const [A,B]=process.argv.slice(2).map(t=>require(path.resolve(t,'keeper.world.cjs')));
async function probe(lib,strict,seed,h,lag){
 const {world,START,H}=lib;
 const w=world(seed,{at:START+h*H+5000-lag});
 if(strict)w.open({requireVerified:true});
 assert.ok((await w.k.look()).ok);w.m.now+=lag;
 assert.ok((await w.k.look()).ok);
 const v=w.k.view(),plan=v.events.find(e=>e.type==='plan');
 const refused=v.events.some(e=>e.why==='unverified');
 let journal=false;
 if(plan&&lag>45000){
  w.m.now+=H;
  assert.ok((await w.k.look()).ok);
  journal=w.k.view().events.some(e=>e.type==='enter'&&e.t===plan.t);
 }
 return {row:plan,refused,holding:!!v.holding,live:v.alive,journal};
}
(async()=>{
 for(const lag of [15000,44000,46000,90000]){
  let plans=0,pass=0,no=0,enter=0;
  for(let seed=21;seed<=30;seed++)for(let h=1;h<=16;h++){
   const a=await probe(A,false,seed,h,lag),b=await probe(B,true,seed,h,lag);
   if(a.row)plans++;if(b.row)pass++;if(b.refused)no++;if(a.journal)enter++;
   if(lag<=45000)assert.deepEqual(a,b);
   else {assert.ok(!b.row&&!b.holding);assert.equal(!!a.row,b.refused);assert.equal(a.live,false)}
  }
  console.log({lag,trials:160,plans,pass,no,enter});
  assert.ok(plans>0);
 }
})().catch(e=>{console.error(e);process.exitCode=1});
