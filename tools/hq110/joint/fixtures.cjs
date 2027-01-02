'use strict';
// The four alternatives are pre-existing outputs represented only as categories.
// No target values are supplied. The open journal does not establish an instructor verdict.
const contract=()=>({
 schema:'hq110.residual.input/1',options:{minClusters:4},
 language:{terms:['timing']},
 factors:[
  {id:'pivot',origin:'diagnostic',fixed:false,values:['a','b'],sources:['note']},
  {id:'body',origin:'diagnostic',fixed:false,values:['part','close'],sources:['note']}
 ],
 variants:[['a','part'],['a','close'],['b','part'],['b','close']].map(([pivot,body],i)=>({
  id:'v'+i,factors:{pivot,body},sources:['note']})),
 groups:[{id:'seen',seen:true,dependsOn:[]},{id:'detail',seen:true,dependsOn:['seen']}],
 observations:['conf','day','tick'].map((id,i)=>({id,group:i===2?'detail':'seen',
  terms:['timing'],sources:['note'],independent:false,observer:'diagnostic'})),
 answers:{
  v0:{conf:'c',day:'a',tick:'x'},v1:{conf:'c',day:'a',tick:'x'},
  v2:{conf:'c',day:'b',tick:'y'},v3:{conf:'c',day:'b',tick:'z'}
 },
 sources:[{id:'note'}]
});
module.exports={contract};
