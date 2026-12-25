'use strict';
// Exercise actual browser handlers through a simulated document; no physical browser or market.
const fs=require('node:fs'),vm=require('node:vm'),A=require('node:assert/strict'),crypto=require('node:crypto');
const html=fs.readFileSync(__dirname+'/focus_page.html','utf8'),js=html.split('<script>')[1].split('</script>')[0];
const elements={},buttons=[{dataset:{symbol:'TEST-A'}},{dataset:{symbol:'TEST-B'}}],calls=[];
const form={elements:new Proxy({style:{value:'scalp'},reason:{value:'проверка'},minutes:{value:'15'}},{get:(x,k)=>x[k]||{value:''}}),reset(){}};
elements.card=form;
function element(id){return elements[id]??={value:'',replaceChildren(...x){this.children=x}}}
const fake=(s,cards=[])=>({id:s+':snap',symbol:s,at_ms:1800000000100,binding:{tab:'synthetic',stream:1},n:0,packet:{events:[]},cards});
let saved=[],current;
const ctx=vm.createContext({crypto,Option:class{constructor(t,v){this.text=t;this.value=v}},
 document:{getElementById:element,querySelectorAll:()=>buttons},
 fetch:async(p,o)=>{const b=JSON.parse(o.body);calls.push([p,b]);let v;
 if(p.endsWith('sessions'))v=saved;
 else if(p.endsWith('select')){current=fake(b.symbol);saved.push(current);v=current}
 else if(p.endsWith('advance')){A.equal(b.snapshot,current.id);v=current}
 else if(p.endsWith('state')){v=saved.find(s=>s.id===b.snapshot);current=v}
 else if(p.endsWith('card')){A.equal(b.snapshot,current.id);A.equal(b.symbol,current.symbol);v={}}
 else throw Error(p);
 return {ok:true,json:async()=>v}
 }});
const flush=()=>new Promise(r=>setImmediate(r));
(async()=>{
 vm.runInContext(js,ctx);await flush();
 await buttons[0].onclick();await element('tick').onclick();
 form.onsubmit({preventDefault(){},submitter:{value:'pass'}});await flush();
 form.onsubmit({preventDefault(){},submitter:{value:'pass'}});await flush();
 const a=calls.filter(([p])=>p.endsWith('card'));A.equal(a.length,2);A.equal(a[0][1].key,a[1][1].key);
 await buttons[1].onclick();
 form.onsubmit({preventDefault(){},submitter:{value:'unknown'}});await flush();
 const b=calls.filter(([p])=>p.endsWith('card')).at(-1)[1];A.equal(b.symbol,'TEST-B');A.notEqual(b.key,a[0][1].key);
 element('saved').value='TEST-A:snap';await element('restore').onclick();A.equal(element('symbol').textContent,'TEST-A');
 console.log('Focus page: select, update, submit, retry, switch, restore OK');
})().catch(e=>{console.error(e);process.exitCode=1});
