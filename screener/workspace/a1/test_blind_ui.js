'use strict';
// Exercise the trusted standalone build with DOM, chart and storage test doubles.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8');
const script=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].at(-1)[1];
const key='hq.blind.v1:/test';
function page(memory=new Map()){
  const nodes={};
  class El {
    constructor(){this.children=[];this.value='';this.textContent='';this.classList={toggle(){},add(){},remove(){}}}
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
  console.log('OK · locked step, TF, storage failure, reload, stale tab, backup, restore, rollback, exit');
})().catch(e=>{console.error(e.stack.slice(-500));process.exitCode=1});
