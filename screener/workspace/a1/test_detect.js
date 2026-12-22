'use strict';
const assert=require('node:assert/strict'), {detect,series}=require('./detect');
const data=require(require('node:path').resolve(process.argv[2]));
const M=900000;
function mirror(rows,axis=200000){
  return rows.map(([t,o,h,l,c,v])=>[t,axis-o,axis-l,axis-h,axis-c,v]);
}
const key=e=>[e.zone.t,e.touch,e.side,e.sweep,e.confirm,e.fvg?.t,e.at,e.code];
const counts={};
let runs=0;
for(const [name,rows] of Object.entries(data)){
  const events=detect(rows);
  const inverse=detect(mirror(rows)).map(e=>key({...e,side:-e.side})).sort();
  assert.deepEqual(inverse,events.map(key).sort());
  assert.equal(series(rows)[240].length,186);
  assert.throws(()=>detect(rows.slice(0,50).concat(rows.slice(51))));
  assert.throws(()=>detect(rows.concat([rows.at(-1)])));
  // Remove all future candles at EVERY settlement time and compare all finished observations.
  for(let n=1;n<=rows.length;n++){
    const until=rows[n-1][0]+M;
    const subset=detect(rows.slice(0,n));
    assert.deepEqual(subset.filter(x=>x.code!=='pending').map(key),
      events.filter(x=>x.code!=='pending'&&x.at<=until).map(key));
    assert.deepEqual(subset.map(e=>[e.zone.t,e.touch,e.side,e.confirm??null]),
      events.filter(x=>x.touch<=until).map(e=>[e.zone.t,e.touch,e.side,e.confirm<=until?e.confirm:null]));
    runs++;
  }
  for(const x of events)counts[x.code]=(counts[x.code]||0)+1;
  console.log(name,events.length,events.filter(e=>e.sweep).length);
}
assert.deepEqual(counts,{sweep:40,timeout1:2,broken1:5,pending:1,reaction:1,nozone:1});
const eth=data.ETH;
const event=detect(eth).find(e=>e.code==='reaction');
assert.equal(event.at,Date.UTC(2025,4,18,17,30));
const j=eth.findIndex(b=>b[0]===event.at-M);
function checkAlter(change,expected){
  const rows=eth.slice(0,j+3).map(r=>r.slice());
  change(rows);
  for(const path of [rows,mirror(rows)]){
    const actual=detect(path).find(e=>e.touch===event.touch&&e.zone.t===event.zone.t);
    assert.equal(actual.code,expected);
  }
}
const high=event.fvg.near;
checkAlter(a=>a[j][4]=high,'weak');
checkAlter(a=>a[j][3]=high,'reaction');
checkAlter(a=>a[j].splice(1,4,2505,2506,2501,2504),'jump15');
checkAlter(a=>a[eth.findIndex(b=>b[0]===event.confirm-M)][3]=high,'used');
checkAlter(a=>{for(let i=j;i<=j+2;i++)a[i].splice(1,4,2560,2570,2540,2550)},'timeout15');
checkAlter(a=>{for(let i=j;i<j+2;i++)a[i].splice(1,4,2560,2570,2540,2550);a[j+2].splice(1,4,2550,2560,high,2520)},'reaction');
console.log(runs,'closed prefixes, mirror symmetry, boundaries, invalidation and missing candles OK');
