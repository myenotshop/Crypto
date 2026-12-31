"""Build only a temporary copy beside the unmodified core and radar folders."""
from pathlib import Path
import shutil,subprocess,sys,tempfile
here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=src.parent) as temp:
    root=Path(temp)
    dst=root/'core'
    shutil.copytree(src,dst)
    shutil.copytree(src.parent/'radar',root/'radar')
    target=dst/'chart.js'
    t=target.read_text()
    def change(old,new):
        global t
        assert t.count(old)==1,old
        t=t.replace(old,new)
    change('let shown=null','let keptPoint=null;\nlet shown=null')
    change(' const keep=current[chosen];',""" const keep=current[chosen]||keptPoint;
 keptPoint=keep&&struct&&state.marks.some(p=>rows[p.i][0]===keep.t&&p.low===keep.low)?{t:keep.t,low:keep.low}:null;""")
    change('if(!same){chosen=-1;current=[]}', 'if(!same){chosen=-1;current=[];keptPoint=null}')
    change("el('Study').onchange=()=>{chosen=-1;", "el('Study').onchange=()=>{keptPoint=null;chosen=-1;")
    change('if(best!==chosen){chosen=best;mark()}', 'if(best!==chosen){keptPoint=null;chosen=best;mark()}')
    change('function mark(){',(here/'review.js').read_text().split('if(typeof module')[0]+'\nfunction mark(){')
    change(" const title=e=>flags.has(e.at)?'BOS · CHoCH?':e.type;", """ const review=state?reviewReverse(rows,state):null;
 const title=e=>review.byBar.has(e.at)?e.type+'?':flags.has(e.at)?'BOS · CHoCH?':e.type;""")
    change(" if(q)list.push", """ if(review&&view.mode==='all')for(const [at,n] of review.byBar)
  if(!state.events.some(e=>e.at===at))list.push(put(at,n.tag==='LL','#ffca77','BOS?',{shape:'square'}));
 if(q)list.push""")
    change("(state.guard!=null?'  ·  Опора '+money(state.guard,digits):'');","""((review.active&&review.active.status!=='same'||event&&review.byBar.has(event.at))?'':state.guard!=null?'  ·  Опора '+money(state.guard,digits):'');""")
    change(" root.dataset.marks=current", """ if(q&&review?.roles.has(q))el('Note').textContent+=' · '+review.roles.get(q);
 const r=review?.active;
 if(r&&r.status!=='same'){
  const first=r.status==='unset'?'Нет действующей точки '+r.tag:r.tag+' '+money(r.named,digits);
  const tail=r.question!=null?' · За меткой уже три тела, за тенью подтверждения нет.':'';
  el('Wait').textContent+=(el('Wait').textContent?'\\n':'')+first+' · крайняя тень '+money(r.wick,digits)+tail+' · Обратный BOS требует проверки.';
 }
 if(event&&review.byBar.has(event.at)){
  el('Context').textContent+=' · Спорная опора, без оценки';
  const disputed=review.byBar.get(event.at);
  if(event.type==='CONF')el('Wait').textContent+=' Спорный BOS по '+disputed.tag+' '+money(disputed.named,digits)+' · CONF только по расчёту от тени '+money(disputed.wick,digits)+'.';
 }
 root.dataset.marks=current""")
    target.write_text(t)
    page=dst/'chart.html'
    page.write_text(page.read_text().replace('CONF отмечает продолжение.', 'BOS? и CONF? отмечают спор по обратной опоре, а не подтверждение. Непройденная точка и крайняя тень могут различаться. После спорного пробоя последующие CONF по тени требуют проверки до следующего BOS модели. CONF отмечает продолжение.'))
    test=dst/'page.test.cjs'
    # Wait for the separate journal job before making a simulated clock jump.
    suite=test.read_text()
    needle='const go=async()=>{m.stale=0;m.now+=30*H;'
    assert suite.count(needle)==1
    ready="await s.page.waitForFunction(()=>['live','lost'].includes(document.getElementById('trFeed').dataset.state),null,{timeout:9000});"
    test.write_text(suite.replace(needle,needle.replace('m.stale=0;',ready+'m.stale=0;'))+(here/'extra.cjs').read_text())
    subprocess.run(['node','build.cjs'],cwd=dst,check=True)
    subprocess.run(['node','--test','--test-concurrency=1','page.test.cjs'],cwd=dst,check=True)
