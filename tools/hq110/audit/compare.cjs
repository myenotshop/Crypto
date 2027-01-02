'use strict';
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
async function run(dir,trial){
 const root=path.resolve(dir),{world,H,START}=require(path.join(root,'keeper.world.cjs'));
 const M=require(path.join(root,'market.js')),Trade=require(path.join(root,'trade.js'));
 const K=fs.readFileSync(path.join(root,'keeper.js'),'utf8');
 const show=Function('s','price','Trade','rules','"use strict";'+K.slice(K.indexOf('function now(){'),K.indexOf('function view(known)'))+';return now()');
 let plans=0,refused=0;
 for(let seed=1;seed<=20;seed++)for(let h=1;h<=16;h++){
   const w=world(seed,{at:START+h*H+5000-60000});if(trial)w.open({requireVerified:true});await w.k.look();
   w.m.now+=60000;assert.ok((await w.k.look()).ok);
   const v=w.k.view();plans+=+!!v.holding;refused+=+v.events.some(e=>e.why==='unverified');
 }
 console.log({trial,plans,refused});assert.deepEqual([plans,refused],trial?[0,32]:[32,0]);
 for(const lag of [30000,45000,45001,60000]){
   const w=world(1,{at:START+9*H+5000-lag});if(trial)w.open({requireVerified:true});await w.k.look();w.m.now+=lag;await w.k.look();
   const v=w.k.view();assert.equal(v.alive,lag<=45000);assert.equal(!!v.holding,!trial||lag<=45000);
   if(lag===30000){
     for(let i=0;i<60&&!w.k.view().events.some(e=>e.type==='exit');i++){w.m.now+=H;await w.k.look()}
     const e=w.k.view().events.find(e=>e.type==='exit');assert.ok(e);
     console.log('existing commitment',e.why,e.net);
     run.exits.push(e);if(trial){w.open();assert.ok(w.k.view().dead)}
   }
 }
 const bar=i=>[i*H,100,101,99,100,1,(i+1)*H-1,100,3];
 const raw=[0,1,2,3].map(bar);
 assert.equal(M.parse(raw.slice(0,2),'1h',1.5*H).closed.length,1);
 assert.equal(M.parse(raw,'1h',3*H).closed.length,3);
 if(trial)assert.throws(()=>M.parse(raw,'1h',1.5*H),/Повторить/);
 else assert.equal(M.parse(raw,'1h',1.5*H).closed.length,3);
 for(const price of [100,101.5]){
   const p=show({trade:{plan:{bar:H,stop:99,d:1},pos:null,equity:10}},[H,price],Trade,()=>Trade.base);
   assert.equal(!!p,!trial||price===100);
 }
}
run.exits=[];
run(process.argv[2],false).then(()=>run(process.argv[3],true)).then(()=>{assert.deepEqual(...run.exits);console.log('OK')}).catch(e=>{console.error(e);process.exitCode=1});
