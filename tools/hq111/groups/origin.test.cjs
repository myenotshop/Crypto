'use strict';
const a=require('node:assert/strict'),path=require('node:path'),{trace}=require('./origin.cjs');
const {inspect}=require(path.resolve(process.argv[2],'tools/hq110/joint/bridge.cjs'));
const totals={};
const inc=k=>totals[k]=(totals[k]||0)+1;
function test(mode,control,rev,x,y,missing){
 const ids=['d','e','f',control],groups=ids.map(id=>({id,seen:false}));
 const input={schema:'hq110.residual.input/2',groups,observations:[],variants:[{id:'v'},{id:'w'}],answers:{v:{},w:{}}};
 const inventory=[];
 if(mode!=='contact')groups[0].dependsOn=['e'];
 if(mode==='all')groups[1].dependsOn=['f'];
 for(const [i,id] of ids.entries()){
  const c=i===3;
  const o={id,group:id,situation:['k','m','n',mode==='contact'?'m':mode==='incomplete'?'x':'k'][i],control:c};
  if(!c)o.value=[x,y,x][i];
  input.observations.push(o);
  input.answers.v[id]=0;input.answers.w[id]=1;
  if(missing&&i===1)delete input.answers.w[id];
  if((mode==='incomplete'||mode==='unresolved')&&c)continue;
  inventory.push({id,origin:'abcc'[i].repeat(64),offset:7,question:c&&mode!=='leak'?2:1});
 }
 if(rev){groups.reverse();input.observations.reverse();inventory.reverse()}
 const initial=structuredClone([input,inventory]);
 let calls=0;
 const r=trace((...args)=>{calls++;return inspect(...args)},input,undefined,inventory);
 a.deepEqual([input,inventory],initial);
 a.deepEqual(Object.keys(r).sort(),['accepted','execution','findings','status']);
 a.equal(r.accepted,false);a.equal(r.execution,false);
 if(['leak','incomplete','unresolved'].includes(mode)){
  a.equal(r.status,mode==='incomplete'?'incomplete':'blocked');
  a.deepEqual(r.findings,[]);a.equal(calls,1);inc(r.status);return;
 }
 a.equal(calls,2);a.equal(r.status,'compared');
 const contradict=x!==y&&(!missing||x===0);
 if(!contradict){a.deepEqual(r.findings,[]);inc('none');return}
 const row=mode==='all'?{reason:'unchanged',members:['d','e','f'],retained:[['d','e','f']],other:[]}:
  mode==='contact'?{reason:'contact-only',members:['e','f'],retained:[],other:[['e'],['f']]}:
  {reason:'expanded',members:['d','e','f'],retained:[['d','e']],other:[['f']]};
 a.deepEqual(r.findings,[row]);inc(row.reason);
}
for(const mode of ['contact','leak','incomplete','unresolved','all','extension'])
for(const id of ['a','z'])for(const rev of [false,true])for(const x of [0,1])for(const y of [0,1])for(const missing of [false,true])
 test(mode,id,rev,x,y,missing);
console.log(JSON.stringify(totals));
