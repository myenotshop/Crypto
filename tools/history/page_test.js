// Run the handout with simulated form controls; no network and no layout assumptions.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const doc=fs.readFileSync(process.argv[2],'utf8');
const tags=Object.fromEntries([...doc.matchAll(/ id="([a-z]+)"/g)].map(m=>[m[1],{value:'',setAttribute(k,v){this[k]=v}}]));
tags.fee.value='7';tags.lag.value='6';tags.filter.value='all';
const box={document:{getElementById:n=>tags[n]}};
vm.runInNewContext(doc.split('<script>')[1].split('</script>')[0],box);
const e=code=>vm.runInNewContext(code,box);
for(const [i,name] of ['one','two'].entries()){
 tags[name].onclick();
 assert.ok(tags.curve.innerHTML.includes('polyline'));
 assert.equal(e('byPhase().length'),[1725,1694][i]);
 assert.ok(tags.kpi.innerHTML.includes(['-0,141%','-0,134%'][i]));
 for(const ticker of ['',...e('[...new Set(ledger.map(r=>r[1]))]')]){
  for(const filter of ['all','touch','loss','stop']){
   tags.ticker.value=ticker;tags.filter.value=filter;tags.filter.onchange();
   const n=e('byPhase().filter(r=>(!$("ticker").value||r[1]===$("ticker").value)&&({all:true,touch:r[7]>=30&&!r[5],loss:r[6]<14,stop:r[5]})[$("filter").value]).length');
   let visible=0;
   do{
    visible+=tags.records.innerHTML.split('<tr>').length-1;
    if(tags.next.disabled)break;
    tags.next.onclick();
   }while(visible<=n)
   assert.equal(n,visible);
   if(filter==='touch'&&!ticker)assert.equal(n,[110,75][i]);
   if(!tags.prev.disabled)tags.prev.onclick()
  }
 }
 for(const fee of ['0','7','14'])for(const lag of ['6','8']){
  tags.fee.value=fee;tags.lag.value=lag;tags.lag.onchange();
  assert.ok(!/NaN|undefined/.test(tags.stress.textContent));
  const mean=e('mean(byPhase().map(x=>x[+$("lag").value]))');
  assert.ok(Math.abs(mean-e('stats[phase].common_lag_'+(lag==='6'?1:2)+'.H.mean_gross'))<1e-8);
 }
}
console.log('OK: two periods, 88 filters with pagination, 12 stress cases');