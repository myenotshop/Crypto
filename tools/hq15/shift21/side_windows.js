'use strict'
// Side timestamps are endpoints relative to the common stage marker, not worker durations.
const pins={
  "L1-50d9250a8ef049709218b1354a91fe1d.json": "d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b",
  "L1-9311e18f50a9436b9529d41503f8c688.json": "fd58cbdab5e63c45e86f9cff7814a5f5db8cacf108aa9c803174f8630e94f70a",
  "L1-9aa7129039fd46f392429424e1c54780.json": "bbd1850d78bf7d462502a1e680fe4154bf6ded6ed7a53472a55e5f7ce837567c",
  "L1-e04f0b781e4a4d618d3a1b80b09fd4ef.json": "ccee3b41075c0627062793e8d7536c2c327cd79052c0feeb6efe35c4f76b996c",
  "L1-e097a161fce14ec6b3536696c9c47045.json": "4faaffacb9112baaacddc55634d070e1a010063742d716f7ef57ab420d019121",
  "L1-fd376b74211740f0ba7013690f787733.json": "86dabc33737c183468ae4157600e17d894f92013a7ef1b0d325cea83dad138ff",
  "cache_result.json": "d42251a35999ae176976bcd123bfe9b6ffe562e8563b96f7df993997211f4dea",
  "readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7",
  "watch.py": "2bf06dead57e4f4e9b9348a64e46cbce493352b8f5e71715f12acaccc0ad9687",
  "quick.py": "f5d914c83aa6f10cff4bb1b98c2ab3dd8281148d97cc07de9cd87d01b4ef8f86",
  "review.json": "06ce765340e55dd706426e9460841a9c1d727a962d38e312505df448ab066b81"
}

const check=(x,m)=>{if(!x)throw Error(m)}
const sum=a=>a.reduce((u,v)=>u+v,0)
const round=x=>+x.toFixed(6)
function analyze(read,digest){
 const files={}
 for(const [f,h]of Object.entries(pins)){
   files[f]=read(f)
   check(digest(files[f])===h,f)
 }
 const seq=(file,terms)=>terms.reduce((p,t)=>{
   const at=files[file].indexOf(t,p);check(at>=p,t);return at+t.length
 },0)
 seq('quick.py',["watch.stage('Разбор урока')",'reading=time.monotonic()', "e['answers']=review(", "e['review_time']=time.monotonic()-reading"])
 seq('readers.py',['def review(folder,meta,limit):','limit.forecast=forecast(', 'def worker(side):',
   "'Готово',len(blocks),len(blocks),True","'Остановлено',progress['parts'],len(blocks),True",'ThreadPoolExecutor(max_workers=2'])
 seq('watch.py',['class Run:',"self.raw['stages'].append([args[0],round(time.monotonic()-self.t,3)])",
   "if not done and action not in ('Из кэша','Прочитано'):return",'self.raw[name]=[n,total,round(time.monotonic()-self.t,3)]'])
 const json=n=>JSON.parse(files[n]),audit=json('review.json'),cache=json('cache_result.json')
 const raw=Object.keys(files).filter(n=>n.startsWith('L1-')).map(json).sort((u,v)=>u.started_utc.localeCompare(v.started_utc))
 check(raw.pop().status==='already_present'&&raw.length===5,'selection')
 const sides=['Codex','Claude Code'],runs=[],past=[0,0],counts=[0,0],last=[null,null]
 const details=['attempt\tstage_s\tend_A_s\tend_B_s\tlater\tdiff_s\tresidual_s\tA_new\tB_new\tA_per_new_s\tB_per_new_s\tpred_A_s\tpred_B_s\terror_max_s\terror_last_run_s']
 for(const [i,r]of raw.entries()){
   check(r.started_utc===audit.active_attempts[i].utc&&counts[0]+counts[1]===r.cache_hits,'order')
   const marks=r.stages.filter(z=>z[0]==='Разбор урока')
   check(marks.length===1,'marker')
   const ts=marks[0][1],end=sides.map(n=>r[n][2]-ts)
   const max=Math.max(...end),min=Math.min(...end),residual=r.review_time-max
   check(min>=0&&residual>=0&&residual<0.1,'rounding envelope')
   const written=sides.map(n=>cache.readers[n].runs[i].count)
   check(sum(written)===cache.saved_by_run[i]&&sum(written)>0,'count')
   const rate=written.map((w,k)=>w?end[k]/w:null)
   const pred=written.map((w,k)=>w&&counts[k]?w*past[k]/counts[k]:null)
   const local=written.map((w,k)=>w&&last[k]!==null?w*last[k]:null)
   const diff=p=>i===0?null:Math.max(...p.filter(t=>t!==null))-max
   const err=diff(pred),recent=diff(local)
   runs.push({end,min,max,err,recent,residual,written})
   details.push([i+1,r.review_time,...end,end[0]>end[1]?'A':'B',max-min,residual,...written,...rate,...pred,err,recent]
     .map(x=>x===null?'-':typeof x==='number'?round(x):x).join('\t'))
   for(const [k,w]of written.entries())if(w){past[k]+=end[k];counts[k]+=w;last[k]=rate[k]}
 }
 const stages=sum(raw.map(r=>r.review_time)),inside=sum(raw.map(r=>r.seconds))
 const later=sum(runs.map(x=>x.max)),earlier=sum(runs.map(x=>x.min)),overhang=later-earlier
 const outside=inside-stages,fixed=inside-later,windows=sides.map((_,j)=>sum(runs.map(x=>x.end[j])))
 check(Math.abs(sum(windows)-later-earlier)<1e-7,'union')
 check(Math.abs(stages-audit.review_s)<0.0005&&Math.abs(inside-audit.metrics.measured_seconds)<0.0005,'historical')
 const goal=audit.metrics.elapsed_seconds/20
 check(Math.abs(goal-audit.target_s)<0.001&&goal>fixed,'target')
 // All endpoints tied to one common marker. No worker count follows from a scale factor.
 const time=(a,b)=>fixed+sum(runs.map(x=>Math.max(x.end[0]/a,x.end[1]/b)))
 const whole=inside/goal,scale=later/(goal-fixed)
 check(Math.abs(time(1,1)-inside)<1e-7&&Math.abs(time(scale,scale)-goal)<1e-7,'rebuild')
 const baseline=raw.at(-1),lastRest=baseline.seconds-baseline.review_time
 const attempts=[1,2,4,8,whole,scale,20,Infinity].map(m=>[Number.isFinite(m)?round(m):'limit',...[
    time(m,1),time(1,m),time(m,m)].map(round)])
 const floor=[time(Infinity,1),time(1,Infinity)]
 check(Math.abs(floor[0]-fixed-windows[1])<1e-7&&Math.abs(floor[1]-fixed-windows[0])<1e-7,'floors')
 const testing=runs.slice(1),err=k=>({mae:round(sum(testing.map(x=>Math.abs(x[k])))/testing.length),
   under:testing.filter(x=>x[k]<0).length,maxAbs:round(Math.max(...testing.map(x=>Math.abs(x[k]))))})
 // A corresponding interval where the faster side first becomes the slower side.
 const thresholds=runs.map(x=>round(x.max/x.min))
 const data=details.join('\n')+'\n'
 return [JSON.stringify({windows:windows.map(round),later:round(later),earlier:round(earlier),overhang:round(overhang),
   outside:round(outside),residual:round(stages-later),fixed:round(fixed),stagePct:round(stages/inside*100),thresholds,
   lastStageOnlyTarget1800:round(baseline.review_time/(1800-lastRest)),goal:round(goal),whole:round(whole),scale:round(scale),
   times:['factor','only A','only B','both'],attempts,pooled:err('err'),previous:err('recent'),table:digest(data)},null,2)+'\n',data]
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reports,work,mode]=process.argv.slice(2)
 const result=analyze(f=>fs.readFileSync(path.join(f.startsWith('L1-')?reports:f.endsWith('.py')?work:
   path.join(__dirname,'../../hq14'),f),'utf8'),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(result[mode==='table'?1:0])
}
