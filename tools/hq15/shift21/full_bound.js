'use strict'
// Whole archived job inventory, unlike the partial retry. Inputs are reports, not task timings.
const pins={
 "../../hq14/cache_result.json": "d42251a35999ae176976bcd123bfe9b6ffe562e8563b96f7df993997211f4dea",
 "../../hq14/archive_audit.py": "222cff4eae3dbf48ad33edb44522696c21774d41d74b7fda1f5c150394ccb3a8",
 "../../hq14/review.json": "06ce765340e55dd706426e9460841a9c1d727a962d38e312505df448ab066b81",
 "../../hq14/capacity.json": "05ec90905e11f6e784f62280f0f73a9f1464874c48c44803f9314baae8bcf6a8",
 "bottleneck.txt": "741adf135bb5a88887e4cd61c08a6fc19748f1d4272ae9adb9e97db184d423b5",
 "roll.txt": "8915707ac3c23d3b1cd7c5413ff7a8a76fda96f03ca419b469c966aa829c8145",
 "bottleneck.py": "b68764d6732ad3fc867bb7652b101596b8bb7a7f9d607122badcdd3e4c80eecb",
 "readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7"
}
const check=(v,m)=>{if(!v)throw Error(m)}
const ms=s=>Math.round(1000*s)
const sum=a=>a.reduce((m,x)=>m+x,0)
const sec=x=>+(x/1000).toFixed(7)
const ratio=x=>+x.toFixed(8)
function calc(read,hash){
  const file={}
  for(const [k,h]of Object.entries(pins)){
    file[k]=read(k)
    check(hash(file[k])===h,k)
  }
  const get=n=>JSON.parse(file['../../hq14/'+n+'.json'])
  const audit=get('cache_result'),result=get('review'),cap=get('capacity')
  check(!result.elapsed_speedup_proven&&!audit.concurrency_verified&&cap.projection_only,'state')
  const work=result.metrics,prep=ms(cap.prep_s),tail=ms(cap.tail_s),wall=ms(work.elapsed_seconds),target=wall/20
  check(ms(work.between_seconds)+ms(work.measured_seconds)===wall&&Math.round(target)===ms(cap.target_s),'wall')
  check(ms(cap.target_s)-prep-tail===ms(cap.available_s),'allowance')
  const sides={}
  for(const who of ['Codex','Claude Code']){
    const x=audit.readers[who],stock=cap.streams[who],{part:p,zoom:z,roll:r}=x.inter_write
    const unseen=[stock.board-p.n,stock.zoom-z.n],first=unseen[0]*ms(p.median_s)+unseen[1]*ms(z.median_s)
    const images=ms(p.elapsed_s)+ms(z.elapsed_s),merged=ms(r.elapsed_s)
    check(r.n===44&&unseen.every(n=>n>=0)&&sum(unseen)===x.estimated_first_writes,'unobserved')
    check(44+stock.board+stock.zoom===x.saved&&sum(x.runs.map(r=>r.count))===x.saved,'jobs')
    check(Math.abs(images+merged+first-ms(x.proxy_review_s[1]))<=2,'sum')
    sides[who]={part:ms(p.elapsed_s),zoom:ms(z.elapsed_s),images,merged,unseen,first,count:x.saved}
  }
  const thirty={}
  for(const [who,v] of Object.entries(sides)){
    const basic=v.images+v.merged
    const row={boardOnly8:sec(v.part/8),zoomOnly8:sec(v.zoom/8),pictures8:sec(v.images/8),all8:sec(basic/8),
      evenIfNoTailFactor:ratio(basic/8/1800000),withTailFactor:ratio(basic/8/(1800000-tail))}
    check(row.pictures8>1800,'pictures')
    thirty[who]=row
  }
  check(thirty['Claude Code'].boardOnly8>1800,'board')
  const b=sides['Claude Code'],counts=[38,5,1]
  const roll=file['bottleneck.txt'].split('\n').filter(x=>/^roll-/.test(x)).map((s,j)=>{
    const v=s.split(' ')
    check(v[0]==='roll-'+j&&+v[1]===counts[j]&&Number.isFinite(+v.at(-1)),'level')
    return ms(+v.at(-1))
  })
  check(roll.length===3&&Math.abs(sum(roll)-b.merged)<=2&&file['roll.txt'].includes('B archived summary timestamps by level 38 + 5 + 1'),'root')
  const root=roll[2],forecasts=audit.forecasts.filter(r=>ms(r.prep_s)===prep)
  for(const f of forecasts){
    const later=Math.max(...Object.values(audit.readers).map(x=>ms(x.proxy_review_s[f.lanes_per_reader])))
    check(Math.abs(prep+tail+later-ms(f.proxy_wall_s))<=51,'forecast')
  }
  const table=['first_model\twidth\tB_total_work_s\tB_floor_with_final_dependency_s\tB_level_floor_s\twall_root_s\twall_levels_s\troot_over_s\tlevels_over_s']
  const cases=[]
  for(const first of [0,b.first]){
    const images=b.images+first,work=images+b.merged,other=work-root,remain=target-prep-tail
    for(let width=1;width<=8;width++){
      const free=other/width+root
      const levels=free+roll[1]*(1/Math.min(5,width)-1/width)
      const conservative=images/width+sum(roll.map((x,i)=>x/Math.min(width,counts[i])))
      check(Math.abs(levels-conservative)<2,'rounding')
      // Equivalent capacity inequality with all calculations in 1/20 milliseconds.
      const lack20=20*other-width*(wall-20*(prep+tail+root))
      check(Number.isSafeInteger(lack20)&&Math.abs(lack20-20*width*(free-remain))<1e-5,'capacity')
      if(first&&width in audit.readers['Claude Code'].proxy_review_s)check(free<=ms(audit.readers['Claude Code'].proxy_review_s[width])+1,'relaxation')
      table.push([first?'median':'zero',width,...[work,free,levels,free+prep+tail,levels+prep+tail,free-remain,levels-remain].map(sec)].join('\t'))
      if(width===8){
        const available=remain-root,limit30=1800000-tail,layer=levels-images/width
        const row={first:sec(first),free:sec(free),levels:sec(levels),over:sec(free-remain),overLevels:sec(levels-remain),
          maximumPrep:sec(target-tail-free),maximumPrepLevels:sec(target-tail-levels),
          cutBeforeRoot:sec(lack20/20),cutImagesLevels:sec((levels-remain)*width),
          requiredSpeedImages:ratio(images/(width*(remain-layer))),
          requiredSpeedImages30NoPrep:ratio(images/(width*(limit30-layer))),
          smallestWidth20:Math.ceil(other/available),smallestWidth30NoPrep:Math.ceil(other/(limit30-root)),
          lowerIfPrep900:sec(free+900000+tail),lowerIfPrepZero:sec(free+tail),
          ceiling20:ratio(wall/(prep+tail+free))}
        check(row.cutBeforeRoot>0&&row.over>0.9,'miss')
        for(const [budget,w]of [[available,row.smallestWidth20],[limit30-root,row.smallestWidth30NoPrep]])
           check(w*budget>=other&&(w-1)*budget<other,'width')
        cases.push(row)
      }
    }
  }
  // Worst rounding in our favour: 0.5 ms on each of the three stage sums, root, preparation,
  // tail and historical wall. Also allow 1 ms total extra to cover internal rounding of input displays.
  const toleranceMs=0.5*(3/8+7/8+1+1+1/20)+1
  const lower=cases[0].over-toleranceMs/1000
  check(lower>0,'robust')
  const fileText=table.join('\n')+'\n',plan=ms(audit.readers['Claude Code'].proxy_review_s[8])
  const stats={wall:sec(wall),target:sec(target),prep:sec(prep),tail:sec(tail),available:sec(target-prep-tail),
    thirty,sides_ms:sides,levels_ms:roll,proxy8:sec(prep+tail+plan),proxyOver:sec(prep+tail+plan-target),
    cases,minimumOverWithRounding:+lower.toFixed(7),hash:hash(fileText)}
  return {stats,table:fileText}
}
module.exports={calc}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reader,mode]=process.argv.slice(2)
 const y=calc(f=>fs.readFileSync(f==='readers.py'?reader:path.join(__dirname,f),'utf8'),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(mode==='table'?y.table:JSON.stringify(y.stats,null,2)+'\n')
}
