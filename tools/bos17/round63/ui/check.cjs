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
