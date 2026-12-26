"""Generate a throwaway browser test using a separate storage key."""
from pathlib import Path
import sys
src,dst=map(Path,sys.argv[1:3])
if src.resolve()==dst.resolve():
    raise SystemExit('Use a separate file')
page=src.read_text(encoding='utf8')
if "key='enot-demo-01:'" not in page:
    raise SystemExit('Missing storage isolation')
page=page.replace("key='enot-demo-01:'","key='enot-check-01:'")
script="""<script>
(()=>{
function ok(check,reason){if(!check) throw Error(reason)}
function fits(){ok(document.documentElement.scrollWidth<=innerWidth,'width '+innerWidth)}
try {
localStorage.removeItem(key);init();openCase(0,false);
let prefix=el('plan').textContent;
for(let n=0;n<5;n++){
 ok(!shown && !el('outcome').textContent && el('outcome').hidden,'leak');
 ok(el('plan').textContent===prefix,'different starting plan');
 fits();
 for(let k of [1,2,0]){
  el('tabs').children[k].click();ok(sel===k,'choice');fits();
 }
 el('reveal').click();fits();
 ok(el('plan').textContent===prefix,'rewritten plan');
 ok(shown&&el('outcome').textContent.includes(['+6','−9','Нет цены','41','верх неизвестен'][n]),'outcome');
 if(n<4)el('new').click();
}
el('historyBtn').click();ok(el('list').children.length===5,'history');el('list').lastChild.click();ok(shown&&active===0,'old');
el('back').click();ok(!shown,'hide');
el('reveal').click();shown=false;active=3;init();ok(shown&&active===0,'restore');
localStorage.setItem(key,'?');init();ok(!el('notice').hidden&&!shown&&!active,'invalid');
localStorage.removeItem(key);document.title='PASS';document.body.textContent='PASS '+innerWidth;
} catch(e){document.title='FAIL';document.body.textContent=e.stack||e.message}
})();
</script>"""
dst.write_text(page.replace('</body>',script+'</body>'),encoding='utf8')
