function track(read) {
 const check=(v,s)=>{if(!v)throw Error(s)}, table=f=>read(f).trimEnd().split('\n').slice(1).map(t=>t.split('\t'))
 const fmt=a=>a.join(',')||'-'
 const course=table('lesson.tsv'), prior=table('../school81/cues.tsv'), imgs=table('../school81/frames.tsv')
 const file='../../../учебная-база/видео-разборы/v2/', hash='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
 const man=JSON.parse(read(file+hash+'.json')), parts=man.chunks.flatMap(h=>JSON.parse(read(file+'parts/'+hash+'/'+h+'.json')))
 check(course.length===2324&&prior.length===2324&&parts.length===378&&imgs.length===579,'sizes')
 const shown=new Map, png=new Map, lines=[null]
 const stats={frames:0,png:0,linked:0}, count=k=>stats[k]=(stats[k]||0)+1
 for(let [i,[num,a,b,src,base,plus,more]] of course.entries()){
   check(+num===i+1&&+a>=(lines[i]?.b||0)&&+a<+b&&prior[i][0]===num&&prior[i][3]===src,'timeline '+num)
   lines.push({n:+num,a:+a,b:+b,base,plus,more,A:new Map,B:new Map,here:[]})
 }
 for(let [j,p] of parts.entries()){
   const a=p.Codex,b=p['Claude Code']
   check(JSON.stringify(a.shown)===JSON.stringify(b.shown),'AB shown')
   for(let [f,t] of a.shown){
     check(Number.isInteger(f)&&t===(f===411613?6860233:Math.round(f*1000/60))&&!shown.has(f),'ms '+f)
     shown.set(f,{t,p:j+1})
   }
   for(let [side,v] of [['A',a],['B',b]]){
     const split=v.observations.split('Связи SRT → кадр (гипотезы): ')
     check(split.length<=2,'marker')
     if(split.length===1)continue
     for(let pair of split[1].split(', ')){
       check(/^\d+→\d+$/.test(pair),'pair')
       let [n,f]=pair.split('→').map(Number),c=lines[n]
       check(c&&v.anchors.includes(f)&&shown.get(f)?.p===j+1&&!c[side].has(f),'link '+pair)
       c[side].set(f,v.zoom.includes(f)?'z':'a')
       count(side)
     }
   }
 }
 for(let [id,t,group,n] of imgs){
   const f=+id,c=lines.find(c=>c&&c.a<=+t&&+t<c.b)
   check(shown.get(f)?.t===+t&&!png.has(f)&&String(c?.n||'-')===n&&['0','E','0E'].includes(group),'png '+id)
   png.set(f,group)
   if(c)c.here.push(f)
 }
 stats.frames=shown.size;stats.png=png.size
 check(stats.A===7430&&stats.B===6208&&stats.frames===16673,'archive')
 const pairs=table('../shift21/paired_links.tsv'), checks=new Set()
 for(let [side,n,,,,,,total,original] of pairs){
   const c=lines[+n],key=side+n
   check(c&&/^[AB]$/.test(side)&&!checks.has(key)&&+total===c[side].size,'sample '+key)
   const adr=Array.from(c[side].keys(),f=>shown.get(f).p+':'+f)
   check(fmt(adr)===original,'addresses '+key)
   checks.add(key);stats.linked+=adr.length
 }
 check(checks.size===399&&stats.linked===1495,'ref')
 let out=['SRT\tс_мс\tдо_мс\tоснова\tдобавки\tуточнения\tPNG_внутри\tA_внутри\tB_внутри\tA_контекст\tB_контекст\tPNG_внутри_без_ссылки_на_эту_реплику']
 for(let c of lines.slice(1)){
   const row=[c.n,c.a,c.b,c.base,c.plus,c.more,fmt(c.here)]
   const both=c.here.filter(f=>c.A.has(f)&&c.B.has(f))
   const was=prior[c.n-1]
   check(was[4]===fmt(c.here)&&was[6]===fmt(both)&&was[5]===(((c.A.size?'A':'')+(c.B.size?'B':''))||'-'),'prior '+c.n)
   if(c.here.length)count('timed')
   if(both.length)count('commonPNG')
   if(both.some(f=>c.A.get(f)==='z'&&c.B.get(f)==='z'))count('commonZoomPNG')
   const unlinked=c.here.filter(f=>!c.A.has(f)&&!c.B.has(f))
   if(unlinked.length)count('someOrphan')
   if(c.here.length&&c.here.length===unlinked.length)count('onlyOrphan')
   for(let inside of [true,false])for(let side of ['A','B']){
     const found=[]
     for(let [f,how] of c[side]){
       const {p,t}=shown.get(f)
       if((t>=c.a&&t<c.b)!==inside)continue
       const g=png.get(f)||'-',k=side+(inside?'In':'Out')
       count(k);if(g!=='-')count(k+'PNG')
       if(checks.has(side+c.n)){count(k+'Sample');if(g!=='-')count(k+'SamplePNG')}
       found.push([p,f,how,g,t].join(':'))
     }
     row.push(fmt(found))
   }
   row.push(fmt(unlinked))
   out.push(row.join('\t'))
 }
 return {data:out.join('\n')+'\n',stats}
}
function verify(read, data) {
 const ok=(v,x)=>{if(!v)throw Error(x)}
 const rows=data.trimEnd().split('\n').slice(1).map(t=>t.split('\t'))
 const seq=v=>v==='-'?[]:v.split(',')
 const join=a=>a.join(',')||'-'
 const root='../../../учебная-база/видео-разборы/v2/',id='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
 const parts=JSON.parse(read(root+id+'.json')).chunks.flatMap(x=>JSON.parse(read(root+'parts/'+id+'/'+x+'.json')))
 const images=new Map(read('../school81/frames.tsv').trimEnd().split('\n').slice(1).map(l=>{let [f,t,g,n]=l.split('\t');return[f,{t,g,n}]}))
 const pending=new Set(), missing=[],addresses=new Map()
 const keys=['Codex','Claude Code']
 parts.forEach((p,i)=>keys.forEach((k,b)=>{
   const src=p[k], tail=src.observations.split('Связи SRT → кадр (гипотезы): ').at(1)||''
   for(let m of tail.matchAll(/([0-9]+)→([0-9]+)/g))pending.add([b,i+1,m[1],m[2]].join('/'))
   for(let [f,t] of src.shown)addresses.set([b,i+1,f].join('/'),[String(t),src.zoom.includes(f)?'z':'a'])
 }))
 const lesson=read('lesson.tsv').trimEnd().split('\n').slice(1)
 ok(rows.length===2324&&pending.size===13638,'initial')
 let lost=0
 for(let [i,row] of rows.entries()){
   let [n,a,b,,,,png]=row
   ok(row.length===12&&+n===i+1&&lesson[i].split('\t').filter((v,j)=>[0,1,2,4,5,6].includes(j)).join('\t')===row.slice(0,6).join('\t'),'lesson')
   let all=Array.from(images).filter(([,v])=>v.n===n).map(([f])=>f),seen=new Set()
   ok(join(all)===png,'list')
   for(let col=7;col<=10;col++)for(let entry of seq(row[col])){
     let [part,f,z,g,t,...extra]=entry.split(':'),side=(col-7)%2
     ok(!extra.length&&pending.delete([side,part,n,f].join('/')),'source')
     ok(addresses.get([side,part,f].join('/'))?.join(' ')===[t,z].join(' '),'metadata')
     ok((+t<+a||+t>=+b)===(col>=9)&&g===(images.get(f)?.g||'-'),'time or group')
     seen.add(f)
   }
   const extra=all.filter(f=>!seen.has(f))
   ok(join(extra)===row[11],'remainder')
   if(extra.length===all.length&&extra.length)missing.push(row.join('\t'))
   lost+=extra.length
 }
 ok(!pending.size&&missing.length===53,'end')
 return {lost,missing}
}
function test(read,data) {
 const [head,...base]=data.trimEnd().split('\n')
 const tests=[[801,7,'-'],[801,7,base[800].split('\t')[7].replace(':z:',':a:')],[801,7,base[800].split('\t')[7].replace(':E:',':0:')],[1233,1,'3840089'],[1250,5,'-'],[1425,7,base[1424].split('\t')[7].replace('260796','260797')],[1587,6,'-'],[2126,6,'378500'],[2127,11,'-'],[2127,8,'356:378500:a:0:6308333'],[2127,10,'356:378500:a:0:6308333'],[2127,10,base[2126].split('\t')[10].replace('6308333','6309300')]]
 for(let [num,i,bad] of tests){
   let copy=base.slice(), row=copy[num-1].split('\t')
   row[i]=bad;copy[num-1]=row.join('\t')
   try {verify(read,[head,...copy].join('\n'))} catch {continue}
   throw Error('accepted '+num+'/'+i)
 }
 return tests.length
}
import {readFileSync} from 'node:fs'
const read=name=>readFileSync(new URL(name,import.meta.url),'utf8').replaceAll('\r','')
const result=track(read)
const files=['screen-a.tsv','screen-b.tsv'].map(p=>read(p).trimEnd().split('\n'))
if(files[0][0]!==files[1][0] || files[0].length!==1163 || [...files[0],...files[1].slice(1)].join('\n')+'\n'!==result.data)throw Error('tables')
const {lost,missing}=verify(read,result.data)
console.log(JSON.stringify({...result.stats,lost,apart:missing.length,rejected:test(read,result.data)}))
