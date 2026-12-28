const fs=require('node:fs'), vm=require('node:vm'), check=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const ids=Object.fromEntries(Array.from(html.matchAll(/id="(\w+)"/g),m=>[m[1],{style:{}}]));
ids.scenario.selectedIndex=0;
const buttons=Array.from(html.matchAll(/<button>/g),()=>({setAttribute(k,v){this[k]=v}}));
check.equal(buttons.length,4);
const doc={getElementById:id=>ids[id],querySelectorAll:()=>buttons};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0], {document:doc});
const unknown='Недостаточно данных';
for (const [i,label] of ['Повтор','Повтор','Первый всплеск','Серия без паузы'].entries()){
 ids.scenario.selectedIndex=i;ids.scenario.onchange();
 for(const [j,btn] of buttons.entries()){
  btn.onclick();
  check.equal(ids.live.textContent,j===0?label:unknown);
  check.equal(ids.past.textContent,j===3?unknown:label);
  check.equal(btn['aria-pressed'],'true');
  check.equal(ids.chart.innerHTML.split('<circle').length,13);
  check(!/NaN|undefined/.test(ids.chart.innerHTML+ids.why.textContent));
  if(j===2)check(ids.why.textContent.includes('-30, -25'));
 }
}
console.log('16/16 view states');
