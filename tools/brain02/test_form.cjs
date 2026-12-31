'use strict';
// Exercise the actual inline submit handler with an unresolved begin request.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {randomUUID}=require('node:crypto');
const html=fs.readFileSync(__dirname+'/page.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const fields=new Proxy({minutes:{value:'15'}},{get:(o,k)=>o[k]||{value:''}});
const form={elements:fields,addEventListener(){}};
const ctx=vm.createContext({document:{getElementById:id=>id==='f'?form:{}},crypto:{randomUUID},setInterval(){},
 fetch:()=>new Promise(()=>{}),sent:[]});
vm.runInContext(script,ctx);
vm.runInContext(`
  snap={id:'s:snap'};sym='TEST-A';begins.set(sym,new Promise(()=>{}));
  api=(path,body)=>{sent.push(body);return new Promise(()=>{})};
`,ctx);
const submit=()=>form.onsubmit({preventDefault(){},submitter:{value:'idea'}});
submit();submit();
assert.equal(ctx.sent.length,2);
assert.ok(ctx.sent[0].key);assert.equal(ctx.sent[0].key,ctx.sent[1].key);
fields.minutes.value='30';submit();
assert.notEqual(ctx.sent[2].key,ctx.sent[1].key);
console.log('Form OK: no begin wait, same retry key, different edited key');
