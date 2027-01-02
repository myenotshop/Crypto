'use strict';
// node tools/hq110/joint/triples.cjs ROOT [--baseline]. All partitions of three indices, one origin.
const assert=require('node:assert/strict'),path=require('node:path');
const {inspect}=require(path.resolve(process.argv[2]||path.resolve(__dirname,'../../..'),'tools/hq110/joint/bridge.cjs'));
const I=[0,1,2],patterns=['000','001','010','011','012'],pairs=[[0,1],[0,2],[1,2]];
// Connected components for edge sets 0,1,2,3,4,5,6,7 as bitsets of members.
const parts=[[1,2,4],[3,4],[2,5],[7],[1,6],[7],[7],[7]];
const t={n:0,physical:0,expectedReports:0,wrongHold:0,split:0,questionOnly:0,
  wrongFresh:0,wrongQuestionOnly:0,extraSupports:0,lostSupports:0,disputed:0,falseNoRule:0},examples={};
for(const key of patterns)for(const pos of patterns)for(const q of patterns){
 const inv=I.map(i=>({id:'o'+i,origin:'a'.repeat(64),offset:+pos[i],question:+q[i]}));
 let suspect=0,physicalEdges=0;
 for(const [k,[i,j]] of pairs.entries()){
  if(pos[i]===pos[j])physicalEdges|=1<<k;
  if(key[i]===key[j]&&(pos[i]!==pos[j]||q[i]!==q[j]))suspect|=(1<<i)|(1<<j);
 }
 const qOnly=suspect&&!pairs.some(([i,j])=>key[i]===key[j]&&pos[i]!==pos[j]);
 for(let graph=0;graph<8;graph++)for(let h=0;h<27;h++){
  let known=0;
  const groups=I.map(i=>{
   const state=Math.floor(h/3**i)%3;
   if(state)known|=1<<i;
   return {id:'g'+i,dependsOn:[],...(state===2?{}:{seen:state===1})};
  });
  pairs.forEach(([i,j],bit)=>{if(graph&(1<<bit))groups[j].dependsOn.push('g'+i)});
  const fresh=parts[graph|physicalEdges].filter(m=>!(m&(known|suspect))).sort();
  for(let values=0;values<8;values++){
   const opposite=([i,j])=>q[i]===q[j]&&((values>>i^values>>j)&1);
   const physical=pairs.some(e=>opposite(e)&&pos[e[0]]===pos[e[1]]);
   const dispute=pairs.some(e=>opposite(e)&&key[e[0]]===key[e[1]]);
   const input={schema:'hq110.residual.input/2',groups,variants:[{id:'zero'},{id:'one'}],
    observations:I.map(i=>({id:'o'+i,group:'g'+i,situation:'k'+key[i],value:(values>>i)&1})),
    answers:{zero:{o0:0,o1:0,o2:0},one:{o0:1,o1:1,o2:1}}};
   const {report:r,accepted,execution}=inspect(input,undefined,inv);
   assert.equal(accepted,false);assert.equal(execution,false);
   t.n++;t.physical+=+physical;t.expectedReports+=+!physical;
   if((r===null)!==physical){t.wrongHold++;examples.hold??={key,pos,q,graph,h,values};continue}
   if(physical)continue;
   if(suspect)t.split++;
   if(qOnly)t.questionOnly++;
   const got=r.clusters.filter(c=>c.fresh).map(c=>c.groups.reduce((m,g)=>m|(1<<+g.slice(1)),0)).sort();
   if(got.join()!==fresh.join()||r.distinguish.pairs.byFresh[fresh.length]!==1){
    t.wrongFresh++;if(qOnly)t.wrongQuestionOnly++;t.extraSupports+=Math.max(0,got.length-fresh.length);t.lostSupports+=Math.max(0,fresh.length-got.length);
    examples.fresh??={key,pos,q,graph,h,values,got,fresh};
   }
   // Removing a disputed pair leaves at most one value. One constant rule always fits it.
   if(dispute){
    t.disputed++;
    if(r.unexplained.variants.noRule){t.falseNoRule++;examples.noRule??={key,pos,q,graph,h,values}}
   }
  }
 }
}
console.log(JSON.stringify({totals:t,examples}));
assert.equal(t.n,216000);
if(process.argv[3]!=='--baseline'&&(t.wrongHold||t.wrongFresh||t.falseNoRule))process.exitCode=1;
