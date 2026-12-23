'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),F=require('./flow.js');
const root=process.argv[2],M=60000,cut=Date.UTC(2025,5,1),data={},ctx={historyData:data,Workspace:{validSymbol:s=>/^[A-Z]+USDT$/.test(s)}};
vm.runInNewContext(['plan-engine.js','scenario.js'].map(f=>fs.readFileSync(f,'utf8')).join('\n')+';this.engine=PlanEngine;this.S=Scenario',ctx);
const load=s=>JSON.parse(fs.readFileSync(root+'/'+s+'USDT.json','utf8'));
const btc=load('BTC').rows,out=[],archive={},audit=[];
function median(a){a.sort((a,b)=>a-b);return (a[5]+a[6])/2}
function sum(a,k){return a.reduce((v,b)=>v+b[k],0)}
function features(x,i){
  const T=x.rows[i-1][0]+M,a=x.rows.slice(i-15,i);
  const first=x.oi[T-20*M],last=x.oi[T-5*M];
  return {tape:x.tape[T]||null,cvd:F.delta(sum(a,5),sum(a,6)),spot:x.spot[T]?F.delta(...x.spot[T]):null,
    oi:first&&last?[last-first,first]:null};
}
for(const s of (process.argv.length>3?process.argv.slice(3):['ETH','SOL','XRP','DOGE','LINK'])){
  const x=load(s),coin=x.coin,a=x.rows;
  const events=[];
  const remember=i=>{const t=a[i-1][0]+M;if(t>=cut-1440*M&&t<=cut)archive[coin+'-'+t]=features(x,i)};
  for(let i=65;i<=a.length;i+=5){
    const S=a[i-1][0]+M,block=a.slice(i-5,i),q=sum(block,5);
    const range=100*(Math.max(...block.map(r=>r[2]))-Math.min(...block.map(r=>r[3])))/block[0][1];
    if(q<100000||range<1)continue;
    const base=median(Array.from({length:12},(_,j)=>sum(a.slice(i-65+j*5,i-60+j*5),5)));
    if(base<=0||q<2*base)continue;
    data[coin]={'1m':a.slice(i-65,i).map(b=>b.slice(0,6))};
    const src=ctx.S.make({symbol:coin,id:coin+(S-5*M),detectedAt:S},false);
    const {choices,m}=ctx.S.inspect(src);remember(i);
    const e={coin,S,choices:[]},hits=[];
    for(const c of choices){
      if(!c.p){e.choices.push({side:c.side,reason:c.reason});continue}
      const p={...c.p,start:S+M},tail=a.slice(i+1,i+61);
      if(S>=cut-1440*M&&S<cut){
        const ideal=ctx.engine.evaluate(c.p,a.slice(i,i+60),S+60*M);
        if(ideal.confirmed&&ideal.confirmed<=cut)remember(i+(ideal.confirmed-S)/M);
      }
      if(i>=a.length||ctx.S.guard(p,[a[i]])){e.choices.push({side:c.side,reason:i>=a.length?'missing':'blocked'});continue}
      const res=ctx.engine.evaluate(p,tail,p.start+tail.length*M);
      e.choices.push({side:c.side,reason:res.confirmed?'confirmed':tail.length<60?'incomplete':res.state});
      if(res.confirmed)hits.push({T:res.confirmed,p});
    }
    audit.push(e);
    if(!hits.length)continue;
    hits.sort((l,r)=>l.T-r.T);const {T,p}=hits[0];
    const j=i+(T-S)/M,d=p.side;
    const recent=a.slice(j-5,j),pre=median(Array.from({length:12},(_,k)=>sum(a.slice(j-65+k*5,j-60+k*5),5)));
    assert.equal(btc[j-1][0]+M,T);
    const f=features(x,j),row={coin,S,T,side:d,exit:d*(recent.at(-1)[4]-p.trigger)/m,
      width:(Math.max(...recent.map(r=>r[2]))-Math.min(...recent.map(r=>r[3])))/m,
      btc:d*(btc[j-1][4]/btc[j-5][1]-1),risk:Math.abs(p.trigger-p.stop)/m,volume:Math.log(sum(recent,5)/pre)};
    for(const k of F.keys){const z=F.ratio(f[k],k);row[k]=z===null?null:z*(k==='oi'?1:d)}
    row.label=F.outcome(p,m,T,a.slice(j,j+30));
    events.push(row);
  }
  let last=0;
  for(const row of events.sort((a,b)=>a.T-b.T||a.S-b.S)){
    row.overlap=row.T<last+30*M;
    if(!row.overlap)last=row.T;
    out.push(row);
  }
}
for(const [file,v] of Object.entries({events:out,audit,archive}))fs.writeFileSync(root+'/'+file+'.json',JSON.stringify(v));
console.log('Candidates',audit.length,'confirmed',out.length,'separate windows',out.filter(r=>!r.overlap).length);
