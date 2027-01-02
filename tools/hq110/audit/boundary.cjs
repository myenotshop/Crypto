'use strict';
// No network, no L1, no stored user data. Use only the disposable OPS03 test world.
const path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]),{world,H,START}=require(path.join(root,'keeper.world.cjs'));
const Source=require(path.join(root,'source.js'));
async function poll(seed,offset){
 const w=world(seed,{at:START+offset-60000});
 await w.k.look();
 w.m.now=START+offset;
 const status=await w.k.look(),v=w.k.view();
 const row=v.events.find(e=>e.type==='plan');
 const out=[status.ok,v.protection,v.alive,!!row,!!v.holding,row&&row.seen-row.t,v.gapCount];
 if(row){
   w.m.now+=15000;
   await w.k.look();
   const after=w.k.view();
   out.push(after.alive,after.protection);
 }
 return out;
}
async function replay(){
 let observed=0,unknown=0,example;
 for(let seed=1;seed<=20;seed++){
   for(let h=1;h<=16;h++){
     const offset=h*H+5000, r=await poll(seed,offset);
     if(r[3]){
       observed++;
       if(r[0]&&!r[2]&&r[1]==='unknown'&&r[4]){
         unknown++;if(!example)example=[seed,h,r];
       }
     }
   }
 }
 console.log('320 synthetic 60s gaps. plans, unknown with virtual position',observed,unknown);
 assert.ok(example);
 const [seed,h]=example;
 console.log('example',JSON.stringify(example));
 for(const lag of [30000,45000,45001,60000]){
   const w=world(seed,{at:START+h*H+5000-lag});
   await w.k.look();w.m.now+=lag;await w.k.look();const v=w.k.view();
   console.log(lag, v.alive,v.protection,!!v.holding,v.events.map(e=>e.type).join(','));
   assert.equal(v.alive,lag<=45000);assert.ok(v.holding);
 }
 // Offers every 4h. Removing the 4h row leaves an 8h gap.
 for(const step of [4,8]){
   const input=[0,step,step*2,step*3].map(i=>({fundingTime:START+i*H,fundingRate:'0.001'}));
   for(const lost of [false,true]){
     const src=Source.make(async()=>input.filter((_,i)=>!lost||i!==1));
     let n;
     try{n=(await src.rates('TEST',START,START+step*3*H)).length}catch(e){n='rejected'}
     console.log('period',step,'missing',lost,'received',n);
     assert.equal(n,lost?(step===4?3:'rejected'):4);
   }
 }
}
replay().catch(e=>{console.error(e);process.exitCode=1});
