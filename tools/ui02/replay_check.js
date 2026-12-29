// Offline event logic only. Use browser_check.py for real layout.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const js=html.split('<script>')[1].split('</script>')[0];
function load(storage){
  const el=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(x=>[x[1],{}]));
  let f=null;
  const c={document:{getElementById:id=>el[id]},localStorage:storage,
    setTimeout:fn=>{f=fn;return 1},clearTimeout:()=>{f=null}};
  vm.runInNewContext(js,c);
  return {el,tick:()=>{if(f)f()}};
}
const mem=new Map();
const db={getItem:k=>mem.get(k)||null,setItem:(k,v)=>mem.set(k,v)};
let a=load(db);
assert(a.el.report.hidden);
assert(a.el.symbol.textContent.includes('TEST-A'));
a.tick();a.el.pause.onclick();
const state=a.el.clock.textContent;
a=load(db);a.tick();
assert.equal(state,a.el.clock.textContent);
a.el.pause.onclick();
for(let i=0;i<6;i++)a.tick();
assert.equal(a.el.report.hidden,false);
assert(a.el.account.innerHTML.includes('107'));
assert(a.el.analysis.innerHTML.includes('−10'));
a=load(db);
assert(a.el.title.textContent.includes('+6'));
a.el.restart.onclick();
assert(a.el.report.hidden);
a.el.next.onclick();
assert.equal(a.el.pause.textContent,'Продолжить');
let b=load(null);
for(let i=0;i<7;i++)b.tick();
assert(b.el.title.textContent.includes('+6'));
console.log('Replay, pause, resume, restart, next, no persistence: OK');
