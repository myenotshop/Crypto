'use strict';
// Exercise the trusted standalone build with DOM, chart and storage test doubles.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8');
const script=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].at(-1)[1];
const key='hq.blind.v3:/test';
function page(memory=new Map()){
  const nodes={};
  class El {
    constructor(){this.style={};this.children=[];this.value='';this.textContent='';this.classList={toggle(){},add(){},remove(){}}}
    get options(){return this.children}
    append(...items){this.children.push(...items)}
    add(item){this.append(item)}
    replaceChildren(...items){this.children=items}
    setAttribute(k,v){this[k]=v}
    showModal(){this.open=true}
    close(){this.open=false}
    reset(){}
    click(){assert.match(this.download,/^A1-blind-\d+\.json$/)}
  }
  for(const m of html.matchAll(/ id="([^"]+)"/g))nodes[m[1]]=new El();
  const get=id=>{assert(nodes[id],id);return nodes[id]};
  const ui=k=>get('b'+k);
  let saved,bars;
  const chart={setData(r){bars=r},study(){}};
  const storage={getItem:k=>memory.get(k)??null,setItem:(k,v)=>memory.set(k,v)};
  const ctx={crypto:require('node:crypto').webcrypto,TextEncoder,location:{pathname:'/test'},localStorage:storage,confirm:()=>true,
    URL:{createObjectURL:b=>{saved=JSON.parse(b.data);return 'blob:test'},revokeObjectURL(){}},
    Blob:class{constructor(parts){this.data=parts.join('')}},setTimeout:f=>f(),document:{body:new El(),getElementById:get,createElement:()=>new El()},
    Option:El,window:{createChart:()=>chart}};
  vm.runInNewContext(script,ctx);
  const submit=()=>ui('Form').onsubmit({preventDefault(){}});
  const backup=async()=>{await ui('Save').onclick();return saved};
  const restore=async v=>{ui('File').files=[{size:42,text:async()=>JSON.stringify(v)}];await ui('File').onchange()};
  if(nodes.fLab)ui('Open').onclick(); // Flow build starts in the archive viewer.
  assert.equal(ui('Error').textContent,'');assert(ui('Lab').open);
  return {ui,submit,backup,restore,storage,bars:()=>JSON.stringify(bars)};
}
(async()=>{
  const memory=new Map(),a=page(memory),{ui,submit,storage}=a;
  const first=a.bars();assert(!ui('Form').hidden&&ui('Run').hidden);
  ui('Step').onclick();assert(!memory.size);assert.equal(first,a.bars());
  ui('60').onclick();assert.notEqual(first,a.bars());ui('15').onclick();assert.equal(first,a.bars());
  ui('Watch').onclick();ui('Reason').value='  ';submit();assert(!memory.size);
  const save=storage.setItem;
  storage.setItem=()=>{throw Object.assign(Error(),{name:'QuotaExceededError'})};
  ui('Reason').value='Причина';submit();
  assert.match(ui('Error').textContent,/недоступно/);assert(!memory.size);assert(ui('Run').hidden);
  storage.setItem=save;
  submit();assert(ui('Form').hidden&&!ui('Run').hidden);
  const v1=await a.backup();
  assert.equal(v1.payload.ops.length,1);
  assert.deepEqual(Object.keys(v1.payload).sort(),['format','ops']);
  assert.deepEqual(Object.keys(v1.payload.ops[0]).sort(),'at choice id known plan stage tf type why'.split(' '));
  const b=page(memory);assert(b.ui('Form').hidden);assert.equal(first,b.bars());
  ui('Step').onclick();assert.notEqual(first,a.bars());
  b.ui('Step').onclick();assert.match(b.ui('Error').textContent,/другой вкладке/);
  const v2=await a.backup();
  const c=page();
  await c.restore({...v2,hash:'x'});assert.match(c.ui('Notice').textContent,/Повреждён/);
  await c.restore(v2);assert.equal(c.bars(),a.bars());assert(c.ui('Form').hidden);
  await c.restore(v1);assert.match(c.ui('Notice').textContent,/откатывает/);
  assert.deepEqual(await c.backup(),v2);
  ui('Exit').onclick();assert(!ui('Lab').open);ui('Open').onclick();assert(ui('Know').checked&&ui('Know').disabled);
  const old=page(),payload={...v2.payload,format:'hq.blind.1'};
  const hash=require('node:crypto').createHash('sha256').update(JSON.stringify(payload,null,2)).digest('hex');
  await old.restore({payload,hash});assert.equal(old.bars(),c.bars());
  assert.deepEqual(await old.backup(),v2);
  const m=page(),el=m.ui;
  for(let i=0;i<100&&el('Plan').hidden;i++){
    if(!el('Form').hidden){el('Watch').onclick();el('Reason').value='Тест';m.submit()}
    el('Next').onclick();
  }
  assert(!el('Plan').hidden&&!el('Form').hidden);
  const atPlan=await m.backup();
  el('Plan').onclick();el('Reason').value='Ретест';
  for(const [field,n] of Object.entries({Entry:'103,147618',Stop:'99,493818',Half:'103,5',Target:'106'}))el(field).value=n;
  m.submit();assert.match(el('Error').textContent,/расходы/);assert(el('Run').hidden);
  el('Fee').value='0,04';m.submit();assert(!el('Run').hidden);
  assert(!el('Past').children.some(n=>n.textContent.includes('Модель M1')));
  for(let i=0;i<12&&!el('Past').children.some(n=>n.textContent.includes('Модель M1'));i++)el('Next').onclick();
  assert.match(el('Past').children.at(-1).textContent,/145 мин/);
  assert(!el('Past').children.at(-1).textContent.includes('Итог с расходами'));
  const copy=page();await copy.restore(await m.backup());
  assert.equal(copy.ui('Past').children.at(-1).textContent,el('Past').children.at(-1).textContent);
  el('Next').onclick();el('Log').onclick();
  assert(el('List').children.some(n=>n.textContent.includes('Спорных')));
  const prior=await copy.backup();prior.payload.format='hq.blind.2';
  prior.hash=require('node:crypto').createHash('sha256').update(JSON.stringify(prior.payload,null,2)).digest('hex');
  const legacy=page();await legacy.restore(prior);
  assert.equal(legacy.ui('Past').children.at(-1).textContent,copy.ui('Past').children.at(-1).textContent);
  const active=page(),u=active.ui;
  await active.restore(atPlan);
  u('Plan').onclick();u('Reason').value='Откат';
  for(const [k,n] of Object.entries({Entry:'103,147618',Stop:'99,493818',Target:'106,801418',Fee:'0,04',Policy:'partial'}))u(k).value=n;
  active.submit();u('Next').onclick();
  assert(!u('Control').hidden&&u('Form').hidden&&u('Run').hidden);
  const control=()=>u('Control').onsubmit({preventDefault(){}});
  u('Reduce').onclick();control();assert.match(u('Error').textContent,/причину/);
  u('Why').value='Пробую снять 50%';control();assert(u('Control').hidden);
  assert.equal(u('Stage').textContent,'Открыто 100% · +150 мин');
  const pending=await active.backup();
  assert.equal(pending.payload.ops.at(-1).choice,'reduce');assert(!('price' in pending.payload.ops.at(-1)));
  const restored=page();await restored.restore(pending);
  assert(restored.ui('Control').hidden);
  u('Next').onclick();u('Next').onclick();assert(u('Reduce').hidden);
  assert.match(u('Stage').textContent,/50%/);
  u('Auto').onclick();control();u('Next').onclick();
  assert(!u('Compare').hidden);
  assert.equal(u('Change').textContent,'+0,200 R');
  assert.match(u('Compliance').textContent,/разрешённый/);
  const end=await active.backup();await restored.restore(end);
  assert.equal(restored.ui('Managed').textContent,u('Managed').textContent);
  assert.equal(restored.ui('Original').textContent,u('Original').textContent);
  await restored.restore(atPlan);assert.match(restored.ui('Notice').textContent,/откатывает/);
  console.log('OK · v1/v2 imports, plan, manual decision, pause, next open, comparison and v3 restore');
  console.log('OK · locked step, TF, storage failure, reload, stale tab, backup, restore, rollback, exit');
})().catch(e=>{console.error(e.stack.slice(0,650));process.exitCode=1});
