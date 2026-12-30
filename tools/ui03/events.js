// Offline event/reload checks for this generated page. No browser layout simulation.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const source=html.split('<script>')[1].split('</script>')[0], data=new Map();
function load(block=false,page=source){
 const els={}, timers=new Map();
 for(const [,id] of html.matchAll(/ id="([^"]+)"/g))els[id]={setAttribute(k,v){this[k]=v}};
 let index=1;
 const sandbox={document:{getElementById:k=>els[k]},
   localStorage:{getItem(k){if(block)throw Error();return data.get(k)??null},
    setItem(k,v){if(block)throw Error();data.set(k,v)}},
   setTimeout(f){timers.set(++index,f);return index},clearTimeout(i){timers.delete(i)}};
 vm.runInNewContext(page,sandbox);
 return {els,timers};
}
const signature=e=>[e.title.textContent,e.why.textContent,e.history.innerHTML,e.cost.textContent,e.rev.textContent];
const rows=[];
for(let i=0;i<6;i++){
 const {els:e,timers}=load();
 e.case.selectedIndex=i;e.case.onchange();
 assert.equal(timers.size,1);
 e.pause.onclick();
 assert.equal(timers.size,0);
 const series=[];
 for(let t=5;t<=8;t++){
   const sig=signature(e);series.push(sig);
   assert.ok(e.facts.innerHTML.includes('Закрыт'));
   assert.equal(e.history.innerHTML.split('<div>').length-1,t-4);
   const prev=e.chart.innerHTML;
   e.b.onclick();assert.deepEqual(sig,signature(e));
   e.a.onclick();assert.deepEqual(sig,signature(e));
   if(![1,3].includes(i))assert.equal(prev,e.chart.innerHTML);
   const restored=load();assert.deepEqual(sig,signature(restored.els));assert.equal(restored.timers.size,0);
   if(t<8)e.next.onclick();
 }
 rows.push(series);assert.ok(e.next.hidden);
 if(i<2)assert.match(e.cost.textContent,/1 мин/);
 if(i===2||i===3)assert.doesNotMatch(e.history.innerHTML,/Отметка |Отмена/);
 e.restart.onclick();assert.equal(timers.size,1);
 for(let j=0;j<3;j++)[...timers.values()][0]();
 assert.equal(timers.size,0);
 assert.deepEqual(signature(e),series.at(-1));
}
assert.deepEqual(rows[0].slice(0,2),rows[4].slice(0,2));
assert.notDeepEqual(rows[0][2],rows[4][2]);
const blocked=load(true).els;
assert.match(blocked.foot.textContent,/Без сохранения/);
assert.deepEqual(signature(blocked),rows[0][0]);
data.set('enot.ui03.1','9999');
assert.deepEqual(signature(load().els),rows[0][3]);
assert.match(rows[5][2][2],/Отметка .*Конфликт данных/);
const broken=load(true,source.replace('"focus":"TEST-A#1"', '"focus":"wrong"'));
assert.equal(broken.els.title.textContent,'Эпизод остановлен');assert.equal(broken.timers.size,0);
broken.els.case.selectedIndex=1;broken.els.case.onchange();
assert.deepEqual(signature(broken.els),rows[1][0]);
console.log('OK: 24 states, two charts, reload, autoplay, no storage, invalid case');
