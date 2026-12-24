import assert from 'node:assert/strict'
import {observer} from './observer.mjs'
const scope={connection:'demo',account:'A',market:'perp',symbol:'TEST',session:'S1'}
const watch=()=>observer(scope,2000)
const order=(kind='LIMIT',extra={})=>({id:'o1',kind,left:4,side:'SELL',status:'ACTIVE',reduceOnly:kind==='STOP',...extra})
function frame(lots=0, seq=1, at=10000) {
  const base={...scope,seq,at,complete:true}
  return {...base,online:true,mode:'VIEW',tradingEnabled:false,
    positions:{...base,lots,oneWay:true},orders:{...base,live:[]},conditional:{...base,live:[]}}
}
const cases=[]
function test(title,fn){fn();cases.push(title)}
const state=(f,now=10000)=>watch()(f,now)
test('Явный ноль без заявок',()=>assert.equal(state(frame()).state,'FLAT'))
test('Открытые встречные ноги не сворачиваются в ноль',()=>{
  const f=frame();f.positions.oneWay=false;assert.equal(state(f).state,'UNKNOWN')
})
test('Входная лимитка при нуле',()=>{
  const f=frame();f.orders.live=[order()];assert.equal(state(f).state,'RESIDUAL')
})
test('Отмена стопа ещё не подтверждена',()=>{
  const f=frame();f.conditional.live=[order('STOP',{status:'CANCEL_PENDING'})]
  assert.equal(state(f).state,'RESIDUAL')
})
test('Частичный выход и отдельное подтверждение отмены',()=>{
  const read=watch()
  const results=[10,4,0,0].map((lots,i)=>{
    const f=frame(lots,i+1,10000+i)
    if(i<3) f.conditional.live=[order('STOP',{left:i===0?10:4,status:i===2?'CANCEL_PENDING':'ACTIVE'})]
    return read(f,f.at)
  })
  assert.deepEqual(results.map(r=>r.state),['OPEN','OPEN','RESIDUAL','FLAT'])
  assert.deepEqual(results.map(r=>r.lots),[10,4,0,0])
})
test('Сторона, количество и флаг reduceOnly',()=>{
  for(const lots of [4,-4]) for(const side of ['BUY','SELL'])
    for(const left of [2,4,10]) for(const reduceOnly of [true,false]) {
      const f=frame(lots); f.conditional.live=[order('STOP',{side,left,reduceOnly})]
      const ok=reduceOnly && (lots<0)===(side==='BUY')
      assert.equal(state(f).stop,!ok?'UNVERIFIED':left===4?'MATCH':left===2?'SHORT':'EXCESS')
    }
})
test('Два стопа не складываются автоматически',()=>{
  const f=frame(8); f.conditional.live=[order('STOP'),order('STOP',{id:'o2'})]
  assert.equal(state(f).stop,'AMBIGUOUS')
})
test('Повтор одного ID не увеличивает объём',()=>{
  const f=frame(8);f.orders.live=[order()];f.conditional.live=[order('STOP')]
  assert.equal(state(f).state,'UNKNOWN')
})
test('Устаревшая версия, переупорядочение и откат времени',()=>{
  const read=watch()
  assert.equal(read(frame(1,3),10000).state,'OPEN')
  for(const f of [frame(0,2),frame(0,3),frame(0,4,9999)]) assert.equal(read(f,10001).state,'UNKNOWN')
  assert.equal(read(frame(0,5),9999).state,'UNKNOWN')
})
test('Чужие строки, разные снимки и пропущенные разделы',()=>{
  for(const part of ['positions','orders','conditional']){
    for(const field of [...Object.keys(scope),'seq','at','complete']){
      const f=frame();f[part][field]='wrong'
      assert.equal(state(f).state,'UNKNOWN')
    }
    const f=frame();delete f[part];assert.equal(state(f).state,'UNKNOWN')
  }
})
test('Неполный новый ответ блокирует запоздавший старый ноль',()=>{
  const read=watch(),f=frame(4,9);delete f.conditional
  assert.equal(read(f,10000).state,'UNKNOWN'); assert.equal(read(frame(0,8),10001).state,'UNKNOWN')
})
test('Нет связи или прав, требуется новая сессия',()=>{
  for(const patch of [{online:false},{mode:'DENIED'},{mode:'TRADE'},{tradingEnabled:true},{account:'B'},null]){
    const read=watch()
    assert.equal(read(patch?{...frame(),...patch}:null,10000).lots,null)
    assert.equal(read(frame(0,2),10001).state,'UNKNOWN')
  }
})
test('Смена сессии исключает старый ответ',()=>{
  const read=observer({...scope,session:'S2'},2000)
  assert.equal(read(frame(),10000).state,'UNKNOWN')
})
test('Невалидный остаток и пустой ответ',()=>{
  for(const v of [null,false,'0',0.1,NaN,Infinity,2**53,undefined]){
    const f=frame();f.positions.lots=v;assert.equal(state(f).state,'UNKNOWN')
  }
  const f=frame();f.orders.live=null;assert.equal(state(f).state,'UNKNOWN')
})
test('Граница давности модели',()=>{
  for(const [now,want] of [[9999,'UNKNOWN'],[12000,'FLAT'],[12001,'UNKNOWN']])
    assert.equal(state(frame(),now).state,want)
})
function* permutations(ids) {
  if (!ids.length) {yield []; return}
  for (const n of ids) for (const tail of permutations(ids.filter(i=>i!==n))) yield [n,...tail]
}
let histories=0, observations=0
test('Все перестановки пяти ответов о позиции и заявках в обе стороны',()=>{
  for (const sign of [1,-1]) for (const path of permutations([1,2,3,4,5])) {
    const read=watch()
    // Earlier confirmed empty, entry, partial fill, pending cancellation, confirmed empty.
    const frames=[null,frame(0,1),frame(sign*10,2),frame(sign*4,3),frame(0,4),frame(0,5)]
    frames[4].conditional.live=[order('STOP',{status:'CANCEL_PENDING',side:sign===1?'SELL':'BUY'})]
    const states=[null,'FLAT','OPEN','OPEN','RESIDUAL','FLAT']
    let max=0
    for(const [i,id] of path.entries()){
      const result=read(frames[id],10000+i)
      assert.equal(result.state,id>max?states[id]:'UNKNOWN')
      if (id<=max) assert.equal(result.lots,null)
      if (id===3 && id>max) assert.equal(result.lots,sign*4)
      max=Math.max(max,id)
      observations++
    }
    histories++
  }
})
assert.equal(histories,240)
test('Неверная версия требует новой сессии',()=>{
  const read=watch()
  assert.equal(read(frame(10,null),10000).state,'UNKNOWN')
  assert.equal(read(frame(0,2),10001).state,'UNKNOWN')
})
test('Повтор не скрывает откат часов',()=>{
  const read=watch()
  read(frame(10),10000)
  read(frame(10),10100)
  assert.equal(read(frame(0,2),10010).state,'UNKNOWN')
})
// Cartesian grid, one isolated read per case. Baseline treats missing position as zero.
const counts={UNKNOWN:0,OPEN:0,RESIDUAL:0,FLAT:0}
let total=0, baselineFalse=0, falseFlat=0, missedFlat=0
for(const permission of ['VIEW','DENIED','TRADE'])
for(const online of [false,true]) for(const age of [100,2100])
for(const lots of [null,0,4,-4]) for(const plain of [null,0,1])
for(const conditional of [null,0,1]) {
  const f=frame(lots);f.mode=permission;f.online=online
  for(const [k,n] of [['orders',plain],['conditional',conditional]]){
    if(n===null) delete f[k]
    if(n===1) f[k].live=[order(k==='orders'?'LIMIT':'STOP',{id:k})]
  }
  const got=state(f,10000+age)
  const valid=permission==='VIEW' && online && age<=2000 && lots!==null && plain!==null && conditional!==null
  const expected=!valid?'UNKNOWN':lots!==0?'OPEN':plain===1||conditional===1?'RESIDUAL':'FLAT'
  const naive=(permission==='VIEW' && online ? (lots??0) : 0)===0
  total++;counts[got.state]++
  if(naive && expected!=='FLAT') baselineFalse++
  if(got.state==='FLAT' && expected!=='FLAT') falseFlat++
  if(got.state!=='FLAT' && expected==='FLAT') missedFlat++
  assert.equal(got.state,expected)
  if(!valid) assert.equal(got.lots,null)
}
assert.deepEqual(counts,{UNKNOWN:420,OPEN:8,RESIDUAL:3,FLAT:1})
console.log(JSON.stringify({cases,histories,observations,total,counts,baselineFalse,falseFlat,missedFlat},null,2))
