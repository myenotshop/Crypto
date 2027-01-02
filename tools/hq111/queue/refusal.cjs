'use strict';
const {obs,fb,setup,warm}=require('./cases.cjs');
const a=require('node:assert/strict'),m=require('./candidate/sentinel.cjs'),prior=require('./base/sentinel.cjs');
const c={...setup(),expires:900},{backlog,...legacy}=c;
for(const first of [null,15,46]){
 for(const mode of ['drain','watch4']){
   const policy=mode==='drain'?c:legacy;
   let g=m.watch(policy);warm(g);let out=0,held=0;
   a.equal(g.ask(obs(14,first)).value,null);
   for(let t=15;t<=142;t++){
     const value=g.ask(obs(t,2+t/100,3)).value;
     if(value!==null)out++;else held++;
     if(t%16===0)g=m.resume(policy,g.save(),g.head());
   }
   a.equal(out,mode==='drain'?0:1);
   for(let t=142;t>=15;t--)g.verify(fb(143+142-t,t,0));
   g=m.resume(policy,g.save(),g.head());
   a.equal(g.ask(obs(271,23,24)).value,mode==='drain'?null:1);
   g.verify(fb(272,271,1));g.verify(fb(273,14,0));
   a.equal(g.ask(obs(274,22,29)).value,1);
   console.log(mode,'first',first,'delayed',out,'shown',held,'hidden','recovered');
 }
}
