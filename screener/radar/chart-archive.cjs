const vm=require('node:vm'),A=require('node:assert/strict'),fs=require('node:fs');
const raw=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(r=>r[1]);
for(const s of scripts)new vm.Script(s);
const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
for(const match of raw.matchAll(/id="(sw\w+)"/g))ids[match[1]]=make();
ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=true;ids.swSymbol.value='BTC';
const other={};
const doc={hidden:false,addEventListener(){},getElementById(id){return id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})},createElement:make};
let calls=0;
const env=vm.createContext({document:doc,AbortController,crypto:require('node:crypto'),setTimeout,clearTimeout,setInterval(){},requestAnimationFrame(){},performance,fetch:async()=>{calls++;throw Error('offline')}});
for(const s of scripts)vm.runInContext(s,env);
const g=ids.swCanvas, count=()=>[...g.innerHTML.matchAll(/data-mark="/g)].length;
(async()=>{
await new Promise(r=>setImmediate(r));A.equal(calls,1);A.ok(!ids.swCanvas.innerHTML);ids.swArchive.onclick();A.equal(count(),6);
console.log(ids.swHeading.textContent,ids.swMeta.textContent,ids.swNote.textContent);
A.match(ids.swWait.textContent,/1 из 2/);
g.onclick({target:{closest:()=>({dataset:{mark:'1'}})}});A.match(ids.swNote.textContent,/49.*733/);
ids.swLayer.checked=false;ids.swLayer.onchange();A.equal(count(),0);A.ok(g.innerHTML.includes('O '));
ids.swLayer.checked=true;ids.swLayer.onchange();
const n=ids.swCount.textContent;ids.swPrev.onclick();A.notEqual(n,ids.swCount.textContent);ids.swNext.onclick();A.equal(n,ids.swCount.textContent);
for(let b of ids.swPeriods.children){
 await b.onclick();
 if(b.dataset.frame.endsWith('s')){A.match(ids.swStatus.textContent,/нет секундных/);continue}
 A.equal(b['aria-pressed'],'true');
 for(let w of ['1','2','3'])for(let m of ['low','high','all']){
  ids.swMode.value=m;ids.swWidth.value=w;ids.swWidth.onchange();
  A.ok(count()>0);A.doesNotMatch(g.innerHTML,/NaN|undefined|Infinity/);
 }
}
A.equal(calls,1);console.log('auto / compare / hide / restore / replay / 81 combinations / offline checks OK')
})().catch(e=>{console.error(e);process.exitCode=1})
