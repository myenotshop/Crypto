'use strict';
// Historical screening, no orders. All prices/volumes from Binance USD-M open M1.
const fs=require('node:fs'), vm=require('node:vm'), path=require('node:path');
const R=vm.runInNewContext(fs.readFileSync(path.join(__dirname,'radar.js'),'utf8')+'\nRadar');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const cut=read('cut.json'), start=cut-480*60000, info=read('exchangeInfo.json');
const names=R.coins(info), data=new Map(), missed=[];
for(const symbol of names.concat('BTCUSDT')){
 try{
  const a=read('raw/'+symbol+'.json');
  if(a.length!==480||!a.every((v,i)=>v[0]===start+i*60000&&v[6]===v[0]+59999&&
     v.slice(1,5).every(x=>+x>0&&Number.isFinite(+x))&&+v[2]>=Math.max(+v[1],+v[4])&&+v[3]<=Math.min(+v[1],+v[4])&&
     Number.isFinite(+v[7])&&+v[7]>=0))throw Error('invalid');
  data.set(symbol,a);
 }catch{missed.push(symbol)}
}
if(!data.has('BTCUSDT'))throw Error('No BTC control');
function at(i){
 const end=start+i*60000, series=s=>R.series(data.get(s).slice(i-R.N,i),end), b=series('BTCUSDT');
 return names.filter(s=>data.has(s)).map(symbol=>{
  const a=series(symbol),f=R.movement(a);
  if(!f)throw Error('Invalid '+symbol);
  return {symbol,...f,btc:R.corr(a.r.slice(-60),b.r.slice(-60)),close:a.c.at(-1)};
 });
}
const by=key=>(a,b)=>b[key]-a[key]||a.symbol.localeCompare(b.symbol);
function result(s,i){
 const next=data.get(s).slice(i+1,i+61);
 if(next.length!==60)throw Error('outcome window');
 const base=+next[0][1];
 const up=100*(Math.max(...next.map(x=>+x[2]))/base-1),down=100*(1-Math.min(...next.map(x=>+x[3]))/base);
 return {hit:Math.max(up,down)>=1.5,up,down};
}
const trials=[];
for(let i=120;i<=420;i+=60){
 const universe=at(i), moved=universe.filter(x=>x.moving).sort(by('score')), pick=moved.slice(0,5), n=pick.length;
 const outcomes=new Map(universe.map(x=>[x.symbol,result(x.symbol,i)]));
 const count=all=>all.filter(x=>outcomes.get(x.symbol).hit).length;
 const hits=universe.filter(x=>outcomes.get(x.symbol).hit);
 const lost=hits.filter(x=>!x.moving), why={};
 for(const x of lost)why[x.reason]=(why[x.reason]||0)+1;
 trials.push({utc:new Date(start+i*60000).toISOString(),n,selected:count(pick),turnover:count([...universe].sort(by('q15')).slice(0,n)),
  range:count([...universe].sort(by('hourBand')).slice(0,n)),qualified:moved.length,qualifiedHits:count(moved),all:universe.length,hits:hits.length,
  missed:lost.length,why,symbols:pick.map(x=>x.symbol)});
}
const sum=k=>trials.reduce((v,x)=>v+x[k],0);
const totals=Object.fromEntries(['n','selected','turnover','range','qualified','qualifiedHits','all','hits','missed'].map(k=>[k,sum(k)]));
const final=at(480).sort(by('score')), candidates=final.filter(x=>x.moving);
const summary={cut,universe:names.length,missed,trials,totals,candidates};
console.log(JSON.stringify(summary,null,2));
