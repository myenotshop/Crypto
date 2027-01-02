'use strict';
const a=require('node:assert/strict'),path=require('node:path'),{trace}=require('./origin.cjs');
const root=path.resolve(process.argv[2],'tools/hq110/joint/bridge.cjs');
const {inspect}=require(root);
const c={schema:'hq110.residual.input/2',groups:[{id:'a',seen:false},{id:'b',seen:false}],
 observations:[{id:'p',group:'a',control:true,value:0,situation:'p'},{id:'q',group:'b',control:true,value:1,situation:'q'}],
 variants:[{id:'zero'},{id:'one'}],answers:{zero:{p:0,q:0},one:{p:1,q:1}}};
const b=c.observations.map((o,i)=>({id:o.id,origin:'a'.repeat(64),question:0,offset:i}));
const closed=status=>({status,findings:[],accepted:false,execution:false});
a.deepEqual(trace(inspect,c,undefined,b),closed('empty'));
c.observations[0].control=false;
for(const mode of ['score','held','block']){
 let calls=0;
 const altered=(...args)=>{
  const r=inspect(...args);
  if(++calls===2){
   if(mode==='score')r.report.unexplained.variants.explainAll++;
   if(mode==='held')r.withheldTargets.push('p');
   if(mode==='block')r.report=null;
  }
  return r;
 };
 a.deepEqual(trace(altered,c,undefined,b),closed('incomparable'));
 a.equal(calls,2);
}
a.throws(()=>trace(inspect,c,undefined,b.concat(b)),/inventory/);
c.observations[1].control=false;
const windows=c.groups.map(({id})=>({id,asset:'asset',start:0,end:5}));
const r=trace(inspect,c,windows,b);
a.deepEqual(r.findings,[{reason:'unchanged',members:['p','q'],retained:[['p','q']],other:[]}]);
a.deepEqual(trace(inspect,c,undefined,b),closed('compared'));
console.log('7 checks');
