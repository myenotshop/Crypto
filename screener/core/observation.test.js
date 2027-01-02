'use strict';
const test=require('node:test'),a=require('node:assert/strict'),S=require('./source.js'),M=require('./market.js'),O=require('./observation.js');
const fs=require('node:fs'),path=require('node:path');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8');
const v={symbol:'DEMO',tf:'1m',source:'live',start:0,cut:120000,asOf:120000,lesson:{direction:1},last:[{tag:'HL'}]};
test('View keeps paper and lesson distinct, suppresses a stale result',()=>{
 for(const [change,state] of [[{},'up'],[{lesson:{direction:-1}},'down'],[{lesson:{direction:0}},'unknown'],
  [{lesson:{direction:1,why:'missing'}},'unknown'],[{lesson:null},'off'],[{asOf:119999},'stale'],[{stale:true},'stale']]){
  const x=O.describe({...v,...change});
  a.equal(x.state,state);a.deepEqual(x.simple,state==='stale'?[]:['HL']);
  for(const k of ['execution','lessonAdmitted','availabilityProven'])a.equal(x[k],false);
  a.throws(()=>x.simple.push('LL'));
 }
 a.throws(()=>O.describe({...v,start:v.cut}));
});
test('Refresh both market clock and stream at most once on the boundary',async()=>{
 const rows=[[0,1,1,1,1,1,59999],[60000,1,1,1,1,1,119999]];
 let clocks=0,reads=0;
 const opt={get:async()=>({serverTime:59999+clocks++}),read:async()=>{reads++;return rows},checked:S.fresh(),tf:'1m',local:()=>60000,parse:M.parse};
 const r=await O.windowAt(opt);a.equal(r.data.closed.length,1);a.equal(r.serverTime,60000);
 a.deepEqual([clocks,reads],[2,2]);clocks=reads=0;
 await a.rejects(()=>O.windowAt({...opt,checked:S.fresh(),get:async()=>{clocks++;return {serverTime:59999}}}),{code:'KLINE_AHEAD'});
 a.deepEqual([clocks,reads],[2,2]);
});
test('The source bundle keeps the risk controls and the two views separated',()=>{
 const b=read('build.cjs'),c=read('chart.js');
 for(const m of ['source.js','lesson1.js','marks.js','observation.js','service.js','memory-view.js','memory.cjs'])a.ok(b.includes("'"+m+"'"));
 a.match(b,/unpack\(memory\)/);a.match(b,/memory\.producer/);a.match(b,/memory\.viewer/);
 a.doesNotMatch(read('trade.js')+read('keeper.js'),/\bLesson1\b|\.\/lesson1\.js|\bObservation\./);
 a.match(c,/Trade\.decisions\(rows,Trade\.base\.width\)/);
 a.match(c,/shown.stale=true/);a.equal((c.match(/Market\.parse\(/g)||[]).length,1);
 a.match(c,/Observation\.windowAt/);
 const names=[...read('chart.html').matchAll(/id="(ch\w+)"/g)].map(m=>m[1]);
 for(const m of c.matchAll(/el\('(\w+)'\)/g))a.ok(names.includes('ch'+m[1]),m[1]);
});
