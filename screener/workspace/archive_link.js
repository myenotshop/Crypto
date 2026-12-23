// Offline integration check. Only evaluate price paths after freezing each pair of hypotheses.
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const historyData=JSON.parse(fs.readFileSync(process.argv[2],'utf8').split('const historyData=')[1].split(';</script>')[0]);
const ctx={historyData,Workspace:{validSymbol:s=>/^[A-Z]+USDT$/.test(s)}};
vm.runInNewContext(['plan-engine.js','scenario.js'].map(f=>fs.readFileSync(f,'utf8')).join('\n')+';this.engine=PlanEngine;this.S=Scenario',ctx);
const M=60000;
let total=0;
const counts={},confirmed={};
for(const [symbol,series] of Object.entries(historyData)){
  const five=series['5m'];
  for(let i=five.length-288;i<five.length;i++){
    const [t,o,h,l,,q]=five[i],v=five.slice(i-12,i).map(r=>r[5]).sort((a,b)=>a-b);
    if(q<100000||q<v[5]+v[6]||100*(h-l)/o<1)continue;
    total++;
    const T=t+5*M;
    const src=ctx.S.make({symbol,detectedAt:T,id:symbol+t},false);
    const choices=ctx.S.inspect(src).choices;
    for(const choice of choices){
      const dir=choice.side===1?'long':'short',by=counts[dir]??={};
      let state='refused';
      if(choice.p){
        const p=choice.p;
        const rows=series['1m'].filter(b=>b[0]>=T&&b[0]<T+p.ttl*M);
        let out;
        for(let n=1;n<=rows.length;n++){
          const cutoff=T+n*M;
          out=ctx.engine.evaluate(p,rows.slice(0,n),cutoff);
          assert.deepEqual(out,ctx.engine.evaluate(p,rows,cutoff));
          if(!['wait','return'].includes(out.state))break;
        }
        state=!out||['wait','return'].includes(out.state)?'incomplete':out.state;
        if(out?.confirmed)confirmed[dir]=(confirmed[dir]||0)+1;
        assert.notEqual(state,'gap');
      }
      by[state]=(by[state]||0)+1;
    }
  }
}
console.log(JSON.stringify({total,counts,confirmed}));
