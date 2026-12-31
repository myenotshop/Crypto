'use strict'
const assert=require('node:assert/strict')
const path=require('node:path'), fs=require('node:fs'), os=require('node:os')
const {spawnSync}=require('node:child_process')
if(process.argv[2])process.env.BOS17_SOURCE=path.resolve(process.argv[2])
const {annotate,score,rank,inspect,cells}=require('./coins.cjs')
let tested=0
function testLabels(p,j,o,c,hits,when,expected){
 for(const s of [1,-1]){
   const mirror=z=>s===1?z:200-z
   const b={o:o.map(mirror),c:c.map(mirror)}
   const e={p,j,B:s*100,sign:s,direction:-s,t:0,when,hits}
   const want=expected.map(k=>k+(s===1?'_down':'_up'))
   assert.deepEqual(annotate(b,e).labels,want)
   tested++
 }
}
// The wick one bar before C1 delays the third hit relative to the first pierce.
// A delay with no missed bar *between* counted bodies is not an internal pause.
testLabels(0,1,[101,101,99,98,97,97,97],[101,99,98,97,97,97,97],{two:1,body:2,late:2,three:2},13,['three'])
// First and second bodies, then a gap and a third qualifying body.
testLabels(0,0,[101,99,102,101,99,98],[99,102,101,99,98,97],{body:3,late:3},13,['pause'])
// Return of the third body followed by another close behind the level.
const o=[101,99,98,101,99,98],c=[99,98,101,99,98,97]
const hits={two:1,body:2,now:2,back:2,retry:3,strong:1}
testLabels(0,0,o,c,hits,13,['strong','bodyReturn','retry'])
testLabels(0,0,o,c,hits,3,['strong','bodyReturn'])
testLabels(0,0,o,c,hits,2,['strong'])
testLabels(0,0,o,c,hits,1,[])
// A doji is skipped. Equality alone is insufficient for a body signal.
testLabels(0,0,[101,99,99,100,100,97],[99,99,100,101,97,96],{two:1,body:4,late:4},13,['pause'])
testLabels(0,0,[101,99,100,101,101,100],[99,100,101,101,100,100],{},13,[])
// Signals on the same date in the same category do not add teaching days.
const demos=['BTC','ETH'].flatMap(coin=>[1,2,3,4].map(day=>({coin,day,labels:['three_up']})))
assert.equal(cells.length,10)
assert.deepEqual(score(demos,['BTC','ETH']).grade,[1,1,3,3])
assert.equal(score(demos,['BTC','ETH']).counts[0],4)
assert(rank({name:'A',grade:[8,1,15,9]},{name:'Z',grade:[7,7,21,17]})<0)
assert(rank({name:'A',grade:[8,1,15,9]},{name:'Z',grade:[8,1,15,9]})<0)
console.log('OK',tested,'mirrored label checks, day deduplication, cap and tie rules')
// Deterministic fixtures isolate the number and timing of required files.
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'bos17-coins-'))
try {
 const run=(mode,ok,needle)=>{
   const cp=spawnSync(process.execPath,[path.join(__dirname,'coins.cjs'),tmp,mode,path.join(tmp,'output')],{encoding:'utf8'})
   if(ok)assert.equal(cp.status,0,cp.stderr)
   else{assert.notEqual(cp.status,0);assert(cp.stderr.includes(needle),cp.stderr)}
 }
 const file=k=>path.join(tmp,k+'.json')
 const synth=(tf,older)=>{
   let s={'1m':60,'15m':900,'1h':3600}[tf]
   let end=Date.parse('2026-12-31T00:00:00Z')/1000-(older?8000*s:0)
   let v=Array.from({length:8000},(_,i)=>10+(i%17)*0.1)
   return {t:v.map((_,i)=>end-(8000-i)*s),o:v,c:v,l:v.map(x=>x-1),h:v.map(x=>x+1),v}
 }
 const assets=['BTC','SOL','ETH','LINK','XRP']
 let sample=synth('15m',true)
 for(let c of assets)fs.writeFileSync(file('older'+c+'15m'),JSON.stringify(sample))
 let key=file('olderBTC15m')
 fs.writeFileSync(key,JSON.stringify({...sample,t:sample.t.map((v,i)=>v+Number(i===40))}))
 run('train',false,'timestamp')
 fs.writeFileSync(key,JSON.stringify({...sample,l:sample.l.map((v,i)=>i===40?99:v)}))
 run('train',false,'olderBTC15m')
 fs.writeFileSync(key,JSON.stringify(sample))
 run('train',true)
 const choice=path.join(tmp,'output','choice.csv')
 const original=fs.readFileSync(choice,'utf8')
 fs.appendFileSync(choice,'bad')
 run('verify',false,'Selection changed')
 fs.writeFileSync(choice,original)
 run('verify',false,'ENOENT')
 for(let tf of ['1m','15m','1h'])for(let older of [true,false]){
   if(older&&tf==='15m')continue
   const content=JSON.stringify(synth(tf,older))
   for(let c of assets)fs.writeFileSync(file((older?'older':'')+c+tf),content)
 }
 run('verify',true)
 assert.equal(fs.readFileSync(choice,'utf8'),original)
 console.log('OK bad timestamp, inconsistent OHLC, isolated train, modified selection, missing verification input, full run')
 const reserve=path.join(tmp,'reserve')
 const second=(mode,ok,needle)=>{
   const cp=spawnSync(process.execPath,[path.join(__dirname,'reserve.cjs'),tmp,mode,reserve],{encoding:'utf8'})
   if(ok)assert.equal(cp.status,0,cp.stderr)
   else{assert.notEqual(cp.status,0);assert(cp.stderr.includes(needle),cp.stderr)}
 }
 // Invalid OHLC in the held-out half must not affect the training selection.
 let test=synth('15m',false)
 const altered={...test,h:test.h.map((v,i)=>i===4000?0:v)}
 fs.writeFileSync(file('BTC15m'),JSON.stringify(altered))
 second('train',true)
 const snapshot=fs.readFileSync(path.join(reserve,'choice.csv'),'utf8')
 second('verify',false,'BTC15m')
 fs.writeFileSync(file('BTC15m'),JSON.stringify({...test,h:test.h.map((v,i)=>i===3999?v+1:v)}))
 second('verify',false,'sha256_json')
 fs.writeFileSync(file('BTC15m'),JSON.stringify(test))
 second('verify',true)
 assert.equal(fs.readFileSync(path.join(reserve,'choice.csv'),'utf8'),snapshot)
 console.log('OK fallback withheld-bar isolation, training digest and unchanged choice')
}finally{fs.rmSync(tmp,{recursive:true,force:true})}
