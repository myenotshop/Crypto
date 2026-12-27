const fs=require('fs'),vm=require('node:vm'),assert=require('assert/strict');
let html=fs.readFileSync('/mnt/data/Enot-Sweep-669.html','utf-8');
let dom={source:{textContent:html.split('id="source">')[1].split('</script>')[0]},filter:{value:'decide'},side:{value:'0'}};
let document={addEventListener(){},getElementById(i){return dom[i]??={}}};
vm.runInNewContext(html.split('<script>')[1].split('</script>')[0]+`
assert.equal(rows.length,126);
for(const f of ['all','steady','weak','skip','decide'])for(const p of [0,1,-1]){
 el('side').value=p;el('filter').value=f;filter();assert.ok(rows.length>0)
 if(f==='all'&&!p)for(let j=0;j<rows.length;j++){
 let r=rows[idx];assert.equal(r.before.length,30);assert.equal(r.after.length,72);
 let a=el('before').innerHTML;assert(!a.includes('NaN'));assert(el('after').hidden);
 toggle();assert.equal(el('before').innerHTML,a);assert(!el('after').hidden);assert(!el('after').innerHTML.includes('NaN'));go(1)
 }}
`,{document,assert});console.log('669 charts verified')
