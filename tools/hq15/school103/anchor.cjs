'use strict'
// Only the historical event selector. No execution, performance or market data.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const crypto = require('node:crypto')
const sim = fs.realpathSync(process.argv[2])
const bytes = fs.readFileSync(sim)
assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),
 'ddab47dcfefaf20fdddba5a1d1a05df0b69435464b0a2e012442ca33a9b7535b')
const {protectedTest,validate} = require(sim)
function fixture(inner, mirror, step, until, shift=0){
  // Tuple = low, open, close, high. Vary just the lower wick of bar 3.
  const seq = [
   [86,89,88,92],[80,88,94,95],[93,94,96,99],[inner,96,98,103],
   [95,98,101,109],[100,101,113,120],[98,113,109,115],[96,109,103,111],
   [90,103,100,108],[96,100,107,112],[100,107,121,123],[110,121,122,125],
   [112,122,124,126],[89,124,89.5,125]
  ]
  const flat = (n,row)=>Array.from({length:n},()=>row)
  const rows=flat(100,[86,89,89,92]).concat(seq.slice(0,until+1))
  if(until===13)rows.push(...flat(16,[89,89.5,89.5,91]))
  const b={t:[],v:[],h:[],l:[],c:[],o:[]}
  for(let [l,o,c,h] of rows){
    if(mirror)[l,o,c,h]=[300-h,300-o,300-c,300-l]
    b.t.push(step*b.t.length); b.v.push(1)
    for(let [key,x] of Object.entries({l,o,c,h}))b[key].push(x+shift)
  }
  return b
}
const output=['tf\ttrend\tbar3_extreme\tbar1_extreme\tbar8_extreme\tactive\tevents\tref\tgoal']
for(const [tf,step] of [['15m',900],['1h',3600]])for(const mirror of [false,true]){
 const price=x=>mirror?300-x:x
 for(const inner of [94,88,90,92]){
  const accept=inner===94||inner===88
  for(const shift of [0,75])for(const until of [10,11,12,13]){
    const b=fixture(inner,mirror,step,until,shift)
    validate(b,tf)
    const {counts,events}=protectedTest(b,'SYNTHETIC',tf,0)
    assert.equal(counts.active,+(accept&&until>=12))
    assert.equal(events.length,+(accept&&until===13))
    if(events.length){
     const e=events[0]
     assert.deepEqual([e.ref,e.goal,e.j,e.p,e.direction],
       [price(90)+shift,price(inner===94?80:88)+shift,113,113,mirror?1:-1])
    }
    if(!shift&&until===13)output.push([tf,mirror?'down':'up',price(inner),price(80),
      price(90),counts.active,events.length,events[0]?.ref??'-',events[0]?.goal??'-'].join('\t'))
  }
 }
}
// Negative controls. Same pierce test downstream, switch just one of the
// continuation closes, keeping the next open continuous.
let tests=0
for(const [tf,step] of [['15m',900],['1h',3600]])for(const mirror of [false,true]){
 for(const inner of [94,88])for(const [bar,value] of [[11,119],[12,119],[12,120],[12,121]]){
  const b=fixture(inner,mirror,step,13)
  b.c[100+bar]=b.o[101+bar]=mirror?300-value:value
  validate(b,tf)
  const {counts,events}=protectedTest(b,'SYNTHETIC',tf,0)
  assert.equal(counts.active,+(value>120))
  assert.equal(events.length,+(value>120))
  tests++
 }
}
assert.equal(tests,32)
const filename=path.join(__dirname,'anchor-test.tsv')
if(process.argv[3]==='--write')fs.writeFileSync(filename,output.join('\n')+'\n')
assert.equal(fs.readFileSync(filename,'utf8'),output.join('\n')+'\n')
console.log('128 prior-anchor checks, 32 continuation controls, no trades')
