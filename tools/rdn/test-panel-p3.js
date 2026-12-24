'use strict';
// Exercise the actual HTTP backend and the panel script with a small DOM
// substitute. This tests behavior and text, not visual layout.
const {spawn}=require('node:child_process'),{once}=require('node:events');
const {join}=require('node:path'),vm=require('node:vm');
const test=require('node:test'),assert=require('node:assert/strict');
for(const route of ['pause','takeover'])test('P3 panel loopback '+route,async t=>{
  const server=spawn(process.execPath,[join(__dirname,'panel-p3.js')]);
  t.after(()=>server.kill());
  const origin=String((await once(server.stdout,'data'))[0]).trim();
  assert.ok(/^http:\/\/127\.0\.0\.1:\d+$/.test(origin));
  const html=await (await fetch(origin)).text(),code=html.split('<script>')[1].split('</script>')[0];
  let offline=false;
  async function load(){
    const elements=Object.fromEntries([...html.matchAll(/id="(\w+)"/g)].map(m=>[m[1],{id:m[1]}]));
    const document={getElementById:id=>elements[id],querySelectorAll:()=>['pause','takeover','loss'].map(id=>elements[id])};
    const context={document,fetch:(path,opts)=>offline?Promise.reject(Error('offline')):
      fetch(origin+path,{...opts,headers:{Origin:origin,...opts?.headers}}),setInterval:()=>{}};
    vm.createContext(context);
    await vm.runInContext(code+';new Promise(resolve=>{function poll(){if(!busy)resolve();else again(poll)}poll()})',
      Object.assign(context,{again:setImmediate}));
    return elements;
  }
  let e=await load();
  assert.match(e.mode.textContent,/Автоматический/);assert.match(e.stop.textContent,/100/);
  await e.pause.onclick();assert.match(e.entry.textContent,/Запрещены/);assert.ok(e.pause.disabled);
  e=await load();assert.match(e.mode.textContent,/паузе/);assert.match(e.stop.textContent,/100/);
  if(route==='takeover'){await e.takeover.onclick();assert.match(e.stop.textContent,/100/);}
  await e.loss.onclick();assert.equal(e.alert.hidden,false);assert.match(e.alert.textContent,/Стоп потерян/);
  if(route==='pause'){assert.match(e.exit.textContent,/Отправлен/);await e.takeover.onclick();}
  else{assert.match(e.exit.textContent,/вручную/);assert.match(e.qty.textContent,/60/);}
  e=await load();assert.match(e.mode.textContent,/Управляешь/);
  assert.ok(e.takeover.disabled&&e.pause.disabled&&e.loss.disabled);
  offline=true;e=await load();assert.match(e.mode.textContent,/не подтверждён/);
  assert.equal((await fetch(origin+'/pause',{method:'POST'})).status,403);
  assert.equal((await fetch(origin+'/resume',{method:'POST',headers:{Origin:origin,'X-Enot':'simulation'}})).status,404);
});
