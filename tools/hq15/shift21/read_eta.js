'use strict'
// Deterministic test of the in-memory ETA. Synthetic time only, one reader.
function analyze(watch,reader,table,tail,digest){
 const check=(x,m)=>{if(!x)throw Error(m)}
 for(const [i,h]of ['2bf06dead57e4f4e9b9348a64e46cbce493352b8f5e71715f12acaccc0ad9687',
   'bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7',
   '2084c80c679b85ca5cf005edbc57d52f93d48fea4bc2acc8efb9e768bf805c84',
   '741adf135bb5a88887e4cd61c08a6fc19748f1d4272ae9adb9e97db184d423b5'].entries())check(digest([watch,reader,table,tail][i])===h,'source '+i)
 const sequence=(s,a)=>a.reduce((i,k)=>{const p=s.indexOf(k,i);check(p>=i,k);return p+k.length},0)
 sequence(watch,['class Meter:','self.origin=done','self.last=now','def estimate(self,now):',
   'not self.origin<self.done<self.total or span<2',
   'seconds=(self.total-self.done)*span/(self.done-self.origin)-(now-self.last)',
   'class State:',"if label=='Из кэша' or name in self.paused:",'track.start=None',
   "track.update(now,'Чтение',done,total,label)",'track.final=True','def waiting(',
   't.start=t.last=now','t.origin=t.done','seconds=s.estimate(t)'])
 sequence(reader,['if width==1:return [func(item) for item in items]','def signal(action):',
   "watch.emit('side',NAMES[side],action,progress['parts']","'zoom':'Увеличение'",'signal(action',
   'if path.is_file()', 'def read_part(', "result=ask(f'part-", "result=ask(f'zoom-",
   "progress['parts']+=1","'Прочитано' if live.seen else 'Из кэша'"])
 const parts=table.trimEnd().split('\n').slice(1).map(l=>l.split('\t')).filter(v=>v[4]==='5')
 const zoom=parts.map(v=>v[6]==='5')
 check(parts.length===158&&parts.every((v,i)=>+v[0]===221+i&&zoom[i]===(+v[8]>0)),'tail')
 const [n,b,z]=[zoom.length,tail.match(/part 157 gaps s ([\d.]+)/),tail.match(/zoom 155 gaps s ([\d.]+)/)]
 check(zoom.filter(Boolean).length===155&&b&&z,'counts')
 const part=+b[1]/157,extra=+z[1]/155,round=x=>+x.toFixed(3)
 // last = most recent side notification, sample = most recent completed count.
 function meter(revised){
   let start,origin,done=0,last,closed=false,paused=false
   function reset(t,k){start=last=t;origin=done=k}
   function observe(t,k,label){
     if(label==='pause'||label==='resume'){paused=label==='pause';reset(t,k);return}
     if(start===undefined||label==='hit'||paused||k<done)reset(t,k)
     if(!revised||k!==done)last=t
     done=k
     if(label==='final')closed=true
   }
   function remaining(t){
     if(closed||paused||!(origin<done&&done<378)||last-start<2)return null
     const x=(378-done)*(last-start)/(done-origin)-(t-last)
     return x>0?x:null
   }
   return {observe,remaining}
 }
 const controls=[]
 for(const rev of [false,true]){
   const m=meter(rev)
   for(const [t,k,event,want]of [[0,0,'open',null],[1,220,'hit',null],[2,221,'done',null],
     [5,222,'done',312],[6,223,'hit',null],[8,224,'done',308],[10,224,'pause',null],
     [20,224,'resume',null],[24,225,'done',612],[25,220,'open',null],[29,221,'done',628],
     [30,221,'final',null]]){
      m.observe(t,k,event);check(m.remaining(t)===want,'reset '+t)
   }
   controls.push(12)
 }
 const rows=['case\tpart_to_zoom\talready_done\tboard_s\tbefore_s\tafter_s\trevised_s\ttrue_read_left_s\tjump_s']
 const results=[]
 for(const variant of ['mean','early','late']){
   // Tilt only the 157 known intervals. Their sum, number of zooms and end time stay fixed.
   const widths=zoom.map((v,i)=>part*(i===0||variant==='mean'?1:1+(variant==='early'?1:-1)*(79-i)/156))
   const total=widths.reduce((x,y)=>x+y,0)+155*extra
   check(Math.abs(total-(part+(+b[1])+(+z[1])))<1e-7,'mass')
   const old=meter(false),rev=meter(true)
   const emit=(t,k,label)=>{for(const m of [old,rev])m.observe(t,k,label)}
   let t=0,paired=0,worse=0,sa=0,sb=0,max=0,unchanged=0,starts=0
   emit(t,220,'hit')
   for(const [i,d]of widths.entries()){
     emit(t,220+i,'board')
     t+=d
     if(zoom[i]){
       const before=old.remaining(t),clean=rev.remaining(t)
       emit(t,220+i,'zoom')
       const after=old.remaining(t),fixed=rev.remaining(t)
       check(before===clean&&clean===fixed,'jump at same count')
       if(i===0)check(before===null&&after===null,'warmup')
       else{
         const jump=d*n/i,real=total-t
         check(after>0&&Math.abs(after-(t*n/i-t))<1e-7,'eta')
         if(before!==null)check(Math.abs(after-before-jump)<1e-7,'jump')
         else starts++
         const format=v=>v===null?'-':round(v)
         rows.push([variant,221+i,i+220,round(d),format(before),format(after),format(fixed),round(real),
            before===null?'-':round(jump)].join('\t'))
         if(fixed!==null){
           paired++
           sa+=Math.abs(after-real);sb+=Math.abs(fixed-real)
           worse+=Number(Math.abs(after-real)>Math.abs(fixed-real))
           max=Math.max(max,jump)
         }
       }
       t+=extra
     }
     emit(t,221+i,'done')
     check(old.remaining(t)===rev.remaining(t),'completed')
     unchanged++
   }
   check(Math.abs(t-total)<1e-7&&old.remaining(t)===null&&rev.remaining(t)===null,'end')
   results.push({variant,read_s:round(t),paired,starts,unchanged,worse,maxJump:round(max),
      meanErrorAtZoom:[round(sa/paired),round(sb/paired)]})
 }
 const body=rows.join('\n')+'\n'
 return [JSON.stringify({synthetic:true,part,extra,controls,results,hash:digest(body)},null,2)+'\n',body]
}
module.exports={analyze}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [work,mode]=process.argv.slice(2),file=(d,n)=>fs.readFileSync(path.join(d,n),'utf8')
 const result=analyze(file(work,'watch.py'),file(work,'readers.py'),file(__dirname,'sheet_overlap.tsv'),
   file(__dirname,'bottleneck.txt'),s=>crypto.createHash('sha256').update(s).digest('hex'))
 process.stdout.write(result[mode==='table'?1:0])
}
