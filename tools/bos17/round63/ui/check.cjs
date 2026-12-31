'use strict';
const [data,core]=process.argv.slice(2),fs=require('node:fs'),path=require('node:path'),A=require('node:assert/strict');
const {scan}=require(path.resolve(core,'structure.js')),{three}=require('../../round2/sim.cjs'),review=require('./review.js');
const lines=fs.readFileSync(path.join(__dirname,'../../binance/manifest.csv'),'utf8').trim().split(/\r?\n/).slice(1);
const counts={same:0,different:0,unset:0,early:0};
for(const l of lines){
 const [file,,,,sha]=l.split(','),raw=fs.readFileSync(path.join(data,file));
 A.equal(require('node:crypto').createHash('sha256').update(raw).digest('hex'),sha);
 const a=JSON.parse(raw);
 for(const b of file.endsWith('1m.json')?[a,three(a)]:[a]){
  const rows=b.t.map((s,i)=>[s*1000,b.o[i],b.h[i],b.l[i],b.c[i]]);
  const full=scan(rows),summary=review(rows,full);
  for(const r of summary.notes){
   counts[r.status]++;
   const before=scan(rows.slice(0,r.at)),p=rows.slice(0,r.at+1),s=scan(p);
   A.equal(before.level,r.named);A.equal(s.guard,r.wick);
   const origin=review(p,s);
   A.equal(origin.active.status,r.status);A.equal(origin.active.question,undefined);
   A.ok([...origin.roles.values()].filter(x=>x.startsWith('Обратная точка')).length<=1);
   if(r.question!=null){
    counts.early++;
    for(const j of [r.question,r.question+1]){
     const seen=rows.slice(0,j),res=review(seen,scan(seen));
     A.equal(res.byBar.has(r.question),j>r.question);
    }
   }
  }
 }
}
A.deepEqual(counts,{same:474,different:86,unset:13,early:11});console.log(counts);

// A previously named high, a more distant wick, then a break of just the high.
// On each prefix neither the conflict nor the eventual CONF may be revealed early.
const setup=[...Array.from({length:24},(_,i)=>[85+i,87+i,84+i,86+i]),
 [109,109,103,104],[104,105,100,101],[101,102,90,98],[98,107,98,106],[106,106,95,100],
 [100,112,99,111],[111,115,110,114],[114,120,112,118],
 [118,119,113,114],[114,115,109,110],[110,111,104,105],
 [105,125,88,89],[89,90,86,87],[87,88,84,85],
 [85,122,84.5,121],[121,123,120.5,122],[122,124,121,123],
 [123,123.5,82,83],[83,83.5,81,82],[82,82.5,80,81]];
for(const mirrored of [false,true]){
 const bars=setup.map(([o,h,l,c],i)=>[60000*i,...mirrored?[300-o,300-l,300-h,300-c]:[o,h,l,c]]);
 for(let i=37;i<bars.length;i++){
  const rows=bars.slice(0,i+1),s=scan(rows),r=review(rows,s);
  const m=s.marks.find(m=>m.i===31);
  if(i<40)A.match(r.roles.get(m),/Обратная точка/);
  else A.match(r.roles.get(m),/Пробой по метке/);
  A.equal(r.byBar.has(40),i>=40);
  A.equal(r.byBar.has(43),i>=43);
  if(i===43)A.equal(s.events.at(-1).type,'CONF');
 }
}
console.log('Disputed continuation: 14 prefixes OK');
