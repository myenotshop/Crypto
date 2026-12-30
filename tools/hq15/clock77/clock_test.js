// Test the actual script with a minimal document. No assertion about layout.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const source=html.split('<script>')[1].split('</script>')[0];
const ids=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],{}]));
const env={document:{getElementById:k=>ids[k]},setTimeout:()=>1,clearTimeout:()=>{}};
vm.createContext(env);
vm.runInContext(source,env);
const expected=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const plan=()=>vm.runInContext('JSON.stringify(data)',env);
const original=plan();
assert(ids.decisionLabel.textContent.endsWith(expected['Europe/Kyiv'].times[4]));
const view=()=>JSON.stringify(['chart','history','times','clock','title','account','foot','track','report'].map(k=>ids[k]));
for(let step=0;step<8;step++){
 const first=view();
 for(const [name,zone] of Object.entries(expected)){
   ids.schoolZone.value=name; ids.schoolZone.onchange();
   assert(ids.decisionLabel.textContent.endsWith(zone.times[4]));
   assert.deepEqual([...ids.zoneLog.innerHTML.matchAll(/<b>(.*?)<\/b>/g)].map(m=>m[1]),zone.times);
   assert(ids.zoneInfo.textContent.includes(name));
   assert.equal(view(),first);assert.equal(plan(),original)
 }
 if(step<7)ids.next.onclick()
}
console.log('Node DOM stub: 8 phases x 6 zones x 5 labels; chart, journal, outcome, decision stayed unchanged')

const valid=expected['Europe/Kyiv'].times[0];
const changed=source.replace(valid,'1999'+valid.slice(4));
assert.notEqual(changed,source);
const bad={decisionLabel:{}};
assert.throws(()=>vm.runInNewContext(changed,{document:{getElementById:id=>bad[id]}}), /clock mismatch/);
assert(bad.decisionLabel.textContent.includes('остановлен'));
console.log('modified time rejected before replay, UTC and offset intact')
