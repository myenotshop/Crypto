'use strict';
const {open}=require('./learner.cjs'),{explore}=require('./discover.cjs');
const names=['a','b','c','d'];
const universe=Array.from({length:16},(_,i)=>({family:'f'+i,x:Object.fromEntries(names.map((k,j)=>[k,(i>>j)&1]))}));
function experiment(code,mode,order=universe){
 const m=open(names),asks=[];
 let t=0;
 // Only the evaluator knows the generator. The candidate sees one verdict at a time.
 const label=({a,b})=>(code>>(a+2*b))&1;
 const pool=order.filter(({x})=>!x.c||!x.d);
 let model=explore(m.save(),m.head(),'lab');
 while(asks.length<12){
  const q=model.ask(pool,mode);if(!q)break;
  const [{family,x}]=pool.splice(pool.findIndex(p=>p.family===q.family),1);
  const id='event'+t;
  m.append({kind:'observe',id,family,x,skill:'lab',split:'learn',at:++t,available:t});
  const y=label(x);
  m.append({kind:'feedback',id,source:'synthetic',at:++t,y});
  asks.push({family,y,remainingBefore:model.possibilities});
  model=explore(m.save(),m.head(),'lab');
 }
 // First freeze answers for the unseen part, only then evaluate them.
 const held=universe.filter(({x})=>x.c&&x.d);
 const predictions=held.map(p=>model.predict(p.x));
 const result={correct:0,wrong:0,abstain:0};
 predictions.forEach(({value},i)=>result[value===null?'abstain':value===label(held[i].x)?'correct':'wrong']++);
 return {code,mode,asks,depth:model.depth,rule:model.rule,state:model.state,remaining:model.possibilities,result};
}
function report(){
 const runs=[],totals={};
 for(const mode of ['first','disagree']){
  const t=totals[mode]={correct:0,wrong:0,abstain:0,requests:0,identified:0,expanded:0};
  for(let code=0;code<16;code++){
   const r=experiment(code,mode);runs.push(r);
   t.requests+=r.asks.length;t.identified+=Number(r.state==='identified');t.expanded+=Number(r.depth===2);
   for(const k of Object.keys(r.result))t[k]+=r.result[k];
  }
 }
 return {totals,runs};
}
if(require.main===module){
 const {totals,runs}=report();
 console.log('{"totals":'+JSON.stringify(totals,null,2)+',"runs":[\n'+runs.map(x=>JSON.stringify(x)).join(',\n')+'\n]}');
}
module.exports={report,experiment,universe};
