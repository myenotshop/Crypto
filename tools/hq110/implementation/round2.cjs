'use strict';
// Independent check. One pair of alternatives, three presentation groups.
// Same key means one point, not three fresh witnesses.
const a=require('node:assert/strict'),path=require('node:path'),{execFileSync}=require('node:child_process');
const root=path.resolve(process.argv[2]);
const {analyze,SCHEMA}=require(path.join(root,'residual.cjs'));
const build=(keys,bits)=>({
 schema:SCHEMA.input,
 variants:[{id:'no'},{id:'yes'}],
 groups:keys.map((_,i)=>({id:'g'+i,seen:!!(bits&(1<<i))})),
 observations:keys.map((k,i)=>({id:'o'+i,group:'g'+i,...(k?{situation:k}:{})})),
 answers:{no:{o0:0,o1:0,o2:0},yes:{o0:1,o1:1,o2:1}}
});
let n=0,bad=0,cli=0,reordered=0;
for(let k=0;k<27;k++)for(let b=0;b<8;b++){
 const keys=[0,1,2].map(i=>[null,'a','b'][Math.floor(k/3**i)%3]);
 const expected=['a','b'].filter(x=>keys.includes(x)&&!keys.some((v,j)=>v===x&&b&(1<<j))).length;
 const data=build(keys,b),r=analyze(data);
 const fresh=r.distinguish.pairs.byFresh;
 n++;
 if(fresh[expected]!==1){if(!bad)console.log('counterexample',keys,b,expected,fresh);bad++}
 if(k%7===0&&b%3===0){
  const out=execFileSync(process.execPath,[path.join(root,'cli.cjs'),'-'],{input:JSON.stringify(data),encoding:'utf8'});
  a.deepEqual(JSON.parse(out),r);cli++;
 }
 data.groups.reverse();data.observations.reverse();data.variants.reverse();
 a.deepEqual(analyze(data),r);reordered++;
}
console.log({n,bad,cli,reordered});
for(const conflict of ['value','prediction','control']){
 const c=build(['x','x','x'],0);
 if(conflict==='value'){c.observations[0].value=0;c.observations[1].value=1}
 if(conflict==='prediction')c.answers.no.o1=1;
 if(conflict==='control')c.observations[0].control=true;
 try{
  const r=analyze(c);
  const via=execFileSync(process.execPath,[path.join(root,'cli.cjs'),'-'],{input:JSON.stringify(c),encoding:'utf8'});
  a.deepEqual(JSON.parse(via),r);
  console.log(conflict,JSON.stringify({keys:Object.keys(r),fresh:r.distinguish.pairs.byFresh,issues:r.issues,gaps:r.gaps.map(g=>g.kind)}).slice(0,680));
 }catch(e){if(e.name!=='ResidualError')throw e;console.log(conflict,e.message)}
}
if(bad)process.exitCode=1;
