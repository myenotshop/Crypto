'use strict';
// Independent expected components on three ordinary groups. All synthetic.
// Edges between any two marked groups arise from their two control contacts.
// Each ordinary group has its own distinct primary address and key.
const a=require('node:assert/strict'),path=require('node:path'),{trace}=require('./origin.cjs');
const {inspect}=require(path.resolve(process.argv[2],'tools/hq110/joint/bridge.cjs'));
const ids=['u','v','w'],pairs=[[0,1],[0,2],[1,2]],all=[0,1,2];
function parts(edges){
 if(edges.length===0)return [[0],[1],[2]];
 if(edges.length===1)return [edges[0],all.filter(i=>!edges[0].includes(i))].sort((x,y)=>x[0]-y[0]);
 return [all];
}
const stats={tables:0,reversed:0,unchanged:0,expanded:0,contactOnly:0,none:0};
for(let graph=0;graph<8;graph++)for(let controls=0;controls<8;controls++)for(let code=0;code<27;code++){
 const values=all.map(i=>Math.floor(code/(3**i))%3),linked=i=>!!(controls&(1<<i));
 const stated=pairs.filter((_,i)=>graph&(1<<i));
 const mixed=pairs.filter(([i,j],k)=>(graph&(1<<k))||(linked(i)&&linked(j)));
 const fails=p=>p.some(i=>values[i]!==0)&&p.some(i=>values[i]!==1);
 const members=p=>p.map(i=>ids[i]);
 const expected=[];
 for(const component of parts(mixed).filter(fails)){
  const prior=parts(stated).filter(p=>component.includes(p[0]));
  const retained=prior.filter(fails).map(members),other=prior.filter(p=>!fails(p)).map(members);
  const reason=prior.length===1?'unchanged':retained.length?'expanded':'contact-only';
  expected.push({reason,members:members(component),retained,other});
  stats[reason==='contact-only'?'contactOnly':reason]++;
 }
 if(!expected.length)stats.none++;
 const data={schema:'hq110.residual.input/2',groups:ids.map(id=>({id,seen:false,dependsOn:[]})),
  variants:[{id:'zero'},{id:'one'}],observations:[],answers:{zero:{},one:{}}},book=[];
 for(const [i,j] of stated)data.groups[i].dependsOn.push(ids[j]);
 for(const i of all){
  for(const control of linked(i)?[false,true]:[false]){
   const id=control?'c'+ids[i]:ids[i];
   if(control)data.groups.push({id,seen:false});
   data.observations.push({id,group:id,situation:ids[i],control,value:control?0:values[i]});
   data.answers.zero[id]=0;data.answers.one[id]=1;
   book.push({id,origin:(control?'f':'abc'[i]).repeat(64),offset:8,question:1});
  }
 }
 const r=trace(inspect,data,undefined,book);
 a.deepEqual(r,{status:'compared',findings:expected,accepted:false,execution:false});
 stats.tables++;data.observations.reverse();data.groups.reverse();book.reverse();
 a.deepEqual(trace(inspect,data,undefined,book),r);stats.reversed++;
}
console.log(JSON.stringify(stats));
