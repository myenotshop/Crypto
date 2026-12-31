function compare(read,extra=false){
 const ok=(x,s)=>{if(!x)throw Error(s)},eq=(a,b,s)=>ok(JSON.stringify(a)===JSON.stringify(b),s)
 const lines=f=>read(f).trimEnd().split('\n'),tab=f=>lines(f).map(s=>s.split('\t'))
 const old=lines('../school87/checks.txt'), other=lines('../school88/checks.txt')
 const one=(rows,prefix)=>{const x=rows.filter(l=>l.startsWith(prefix));ok(x.length===1,prefix);return x[0]}
 const groups=key=>Array.from(one(old,key+' [(').matchAll(/\((\d+), (\d+), (\d+), (\d+)\)/g),m=>m.slice(1).map(Number))
 const may=key=>old.filter(s=>s.startsWith(key+' ')&&!s.includes('vs')).map(s=>{let [f,x,h,t,b,l,c]=s.split(' ').map(Number);return [h,t,b,l,c>200?1:0]})
 const apr=lines('../school88/followup.md').filter(l=>/^\| (Максимум|Верх тела|Низ тела|Минимум) \|/.test(l)).map(l=>l.split('|').slice(2,-1).map(Number))
 const rows=tab('lesson.tsv'),png=tab('../school81/frames.tsv'),screen=tab('screen-b.tsv')
 const srt=read('../../../курс-транскрипции/1. Лекція Структура ринку.srt').trim().split(/\n\n+/).map(x=>x.split('\n'))
 const ms=x=>x.split(/[:,]/).reduce((v,p,i)=>v*(i===3?1000:60)+Number(p),0)
 const anchors=[[1325,'нижче',47],[1417,'Недостатньо',9],[1419,'Недостатньо',47],[1423,'такої ж протилежної',9],[1424,'бича',47],[1425,'друга',9],[1443,'мінімум три',9],[1445,'так і є',47],[1510,'достатньо',47],[1514,'Hover High',47],[1609,'третя',50],[1611,'корекція',50],[2044,'бажано',9],[2047,'нижче',9],[2050,'чорної',9],[2053,'вище',9],[2054,'фактор',9],[2125,'напрямок',9]]
 for(let [n,phrase,k] of anchors){
   let [id,time,...words]=srt[n-1],r=rows[n]
   ok(+id===n&&r[0]===id&&words.join(' ').includes(phrase)&&r.slice(4,7).join(',').split(',').includes(String(k)),'cue '+n)
   eq(time.split(' --> ').map(ms),r.slice(1,3).map(Number),'clock '+n)
 }
 const shots=[[245754,0],[259555,1418],[259627,1419],[260623,1424],[264094,1443],[274155,1510],[274288,1511],[274526,1513],[290072,1609],[290073,1609],[366202,2053],[366301,2054],[380063,2138]]
 for(let [f,n] of shots){
   const match=png.filter(r=>+r[0]===f)
   ok(match.length===1,'image '+f)
   const [,t,,cue]=match[0]
   ok(+t===Math.round(f*1000/60)&&cue===(n?String(n):'-'),'stamp '+f)
   if(n)ok(screen[n-1162][0]===cue&&screen[n-1162][6].split(',').includes(String(f))&&+rows[n][1]<=+t&&+t<+rows[n][2],'interval '+f)
   else ok(+rows[1326][2]<+t&&+t<+rows[1327][1],'gap')
 }
 eq(groups(259555),groups(259627),'feb duplicate')
 eq(may(366202),may(366301),'may duplicate')
 const raw=tab('march.tsv').slice(1)
 const geometry=k=>raw.filter(r=>+r[0]===k).map(r=>r.slice(2).map(Number))
 const measured=geometry(274288)
 eq(measured,geometry(274526),'two views')
 eq(raw.map(r=>+r[1]),[1161,1172,1184,1196,1208,1161,1172,1184,1196,1208],'axis')
 const bars=(v,c)=>{ok(v.length===c.length,'length');return v.map((a,i)=>a.concat(+c[i]))}
 const extract=one(lines('../school88/verify.py').map(l=>l.trim()),'(274288,[').split('],[')[0]
 const mar=Array.from(extract.matchAll(/\((\d+),(\d+),(\d+),(\d+)\)/g),m=>[null,+m[2],+m[3],null,+m[4]])
 eq(mar.map(a=>a[4]),[0,0,1,1,0],'March')
 eq(one(old,'x 365803 '),'x 365803 2050 1268','cursor')
 ok(screen[2050-1162][6].split(',').includes('365803'),'cursor time')
 eq(measured.map(([h,t,b,l,c])=>[null,t,b,null,c]),mar,'body and direction')
 const cases={
  J:bars(groups(245754),'000'),
  F0:bars(groups(259555).slice(0,4),'0010'),
  F1:bars(groups('Feb'),'0010'),
  M:measured,
  A:bars(Array.from({length:6},(_,j)=>apr.map(a=>a[j])),'011001'),
  Y:may(366202)
 }
 eq(cases.Y.map(a=>a[4]),[0,1,0,1,0,1,0,1],'may colors')
 const al=tab('../school98/alignment.tsv').slice(1)
 for(let [id,first] of [['F0',12],['F1',22]]){
   const group=al.filter(a=>+a[1]>=first&&+a[1]<first+4)
   eq(group.map(a=>[+a[4],+a[5],a[2]==='С'?1:0]),cases[id].map(a=>[a[1],a[2],a[4]]),'repeat body')
   cases[id+'R']=group.map(a=>[null,+a[7],+a[8],null,a[2]==='С'?1:0])
 }
 const close=([h,t,b,l,c])=>c?t:b
 for(let [id,f] of [['F0',259555],['F1',260623],['M',274288],['A',290073]]){
   let txt=one(other,(id==='A'?'LL ':'')+f+' ')
   eq(JSON.parse(txt.slice(txt.indexOf('['))),cases[id].map(close),'cross '+id)
 }
 eq(cases.A.slice(0,-1).map(close),JSON.parse(one(other,'LL 290072 ').slice(10)),'before')
 for(let a of Object.values(cases))for(let [h,t,b,l,c] of a)ok((h===null||h<=t)&&t<b&&(l===null||b<=l)&&[0,1].includes(c),'body')
 eq(cases.F1.map(a=>a[4]),JSON.parse(one(old,"260623 [").slice(7)).map(x=>+(x>200)),'Feb order')
 const names=['максимум','верх','низ','минимум','открытие','закрытие','середина тела','середина диапазона']
 const values=([h,t,b,l,c])=>[h,t,b,l,c?b:t,c?t:b,(t+b)/2,h===null?null:(h+l)/2]
 const order=['J','F0','F1','M','A','Y']
 if(extra){
   ok(createHash('sha256').update(read('sequence-edges.tsv')).digest('hex')==='972647c52ab19e33c262842e3996ab76e15fb1b3fb333a0603a139818c4a5a64','edge input changed')
   const edge=tab('sequence-edges.tsv').slice(1)
   for(let [key,f,x] of [['J',245754,1065],['F0',259555,1214],['F1',260623,1182],['M',274288,1149]]){
     let row=edge.filter(a=>+a[0]===f&&+a[1]===x)
     ok(row.length===1&&row[0][6]==='1','prior')
     cases[key].unshift(row[0].slice(2).map(Number))
   }
 }else order.push('F0R','F1R')
 const out=[['перенос','база','признак_при_росте',...order,'J_F1_A','F0_отказ','май_слова','март_строго']]
 for(let mirror of [true,false])for(let near of [false,true])for(let m=0;m<8;m++){
   const deltas=order.map(id=>{
     const up=['A','Y'].includes(id),a=cases[id]
     const positions=a.map((v,i)=>v[4]===+up?i:-1).filter(i=>i>=0)
     const metric=mirror&&!up?[3,2,1,0,4,5,6,7][m]:m
     const ds=positions.slice(1).map((i,j)=>{
       const ref=extra?(near?a.slice(0,i).findLastIndex(v=>v[4]!==+up):positions[0]):near?i-1:positions[j]
       ok(ref>=0&&ref<i,'earlier')
       const x=values(a[i])[metric],y=values(a[ref])[metric]
       if(x===null||y===null)return null
       const diff=up?y-x:x-y
       const means=a.map(([h,t,b,l,c])=>[h,t,b,l,c?b:t,close([h,t,b,l,c]),t+b,h===null?null:h+l][metric])
       ok(diff*(metric>=6?2:1)===(up?-1:1)*(means[i]-means[ref]),'double')
       return diff
     })
     ok(ds.length===(id==='Y'?3:2),'pairs')
     return ds
   })
   const strict=a=>a.includes(null)?'?':a.every(d=>d>0)?'да':'нет'
   const groups=deltas.map(ds=>ds.map(x=>x===null?'?':x).join(','))
   if(!extra)for(let [i,j] of [[1,6],[2,7]])if(!deltas[j].includes(null))eq(deltas[i].map(Math.sign),deltas[j].map(Math.sign),'second scale')
   out.push([mirror?'зеркально':'буквально',extra?(near?'последняя по тренду':'первая встречная'):near?'сосед':'встречная',names[m],...groups,strict([0,2,4].flatMap(i=>deltas[i])),strict(deltas[1])==='нет'?'да':'нет',deltas[5].map(Math.sign).join()==='-1,1,1'?'да':'нет',strict(deltas[3])])
 }
 return out.map(r=>r.join('\t')).join('\n')+'\n'
}
function testN(read,output){
 const must=(v,msg)=>{if(!v)throw Error(msg)}
 const rows=output.trimEnd().split('\n').slice(1).map(l=>l.split('\t'))
 must(rows.length===32&&new Set(rows.map(r=>r.slice(0,3).join())).size===32,'matrix')
 const parse=v=>v.split(',').map(x=>x==='?'?null:Number(x))
 const stable=a=>a.every(v=>v!==null&&Math.abs(v)>2)
 const pass=rows.filter(r=>r.slice(11,14).every(x=>x==='да'))
 const unknown=pass.filter(r=>r[14]==='?')
 const strict=pass.filter(r=>r[14]==='да')
 must(strict.length===2&&strict.every(r=>r[0]==='буквально'&&r[1]==='встречная')&&strict.map(r=>r[2]).join()==='максимум,верх','narrow')
 must(stable(parse(strict[0][6]))&&!stable(parse(strict[1][6])),'margin')
 const edges=[]
 for(let u=-1;u<=1;u++)for(let v=-1;v<=1;v++)edges.push((453+v)-(451+u))
 must(Math.min(...edges)===0&&Math.max(...edges)===4,'shift')
 const lines=['вариант\tбаза\tпризнак_вверх\tпример\tномер_пары\tразность\tминимум\tмаксимум']
 for(let row of rows)for(let j=3;j<=10;j++)parse(row[j]).forEach((d,i)=>{
   if(d!==null&&Math.abs(d)<=2)lines.push([...row.slice(0,3),['J','F0','F1','M','A','Y','F0R','F1R'][j-3],i+1,d,d-2,d+2].join('\t'))
 })
 const keys=rows.filter(r=>r[0]==='зеркально'&&r[1]==='встречная'&&r[2]==='закрытие')[0]
 must(keys.slice(3,9).join('/')==='107,158/5,-26/145,51/83,-50/37,99/-98,43,14','closes')
 const cols=rows.filter(r=>r[0]==='зеркально'&&r[1]==='сосед'&&r[2]==='закрытие')[0]
 must(cols.slice(3,9).join('/')==='107,158/5,23/145,73/83,31/37,152/7,132,28','adjacent')
 const bad=[
 ['march.tsv','274526\t1208\t415','274526\t1208\t410'],
 ['march.tsv','274288\t1161','274288\t1172'],
 ['../school87/checks.txt','x 365803 2050 1268','x 365803 2050 1256'],
 ['../school87/checks.txt','366202 1256 649','366202 1256 648'],
 ['../school87/checks.txt','366301 1279 614 651 783 791 225','366301 1279 614 651 783 791 154'],
 ['../school87/checks.txt','260623 [153, 154, 225, 154]','260623 [153, 225, 154, 154]'],
 ['../school88/verify.py','(1172,451,534,0)','(1172,450,534,0)'],
 ['../school88/checks.txt','LL 290072 [859, 678, 641, 646, 694]','LL 290072 [859, 678, 641, 646, 694, 542]'],
 ['../school88/followup.md','|821|678|641|641|646|542|','|821|678|641|641|646|642|'],
 ['../school98/alignment.tsv','260623\t24\tС','260623\t24\tТ'],
 ['../school81/frames.tsv','290073\t4834550','290073\t4834533'],
 ['../school81/frames.tsv','245754\t4095900\tE\t-','245754\t4095900\tE\t1326'],
 ['lesson.tsv','1510\t4569080\t4569900\t66/53\t47','1510\t4569080\t4569900\t66/53\t9'],
 ['../../../курс-транскрипции/1. Лекція Структура ринку.srt','формуватися, бажано, кожна','формуватися, завжди, кожна'],
 ['../../../курс-транскрипции/1. Лекція Структура ринку.srt','Тобто, даної свічки чорної.','Тобто, даної свічки білої.']
 ]
 for(let [f,a,b] of bad){
   const orig=read(f),alt=orig.replace(a,b)
   must(orig!==alt,'no test '+a)
   let failed=false
   try {failed=compare(p=>p===f?alt:read(p))!==output} catch {failed=true}
   must(failed,'undetected '+a)
 }
 const result={rows:rows.length,firstFourAndMay:pass.length,MarchUnknown:unknown.length,MarchNegative:pass.length-unknown.length-strict.length,MarchPositive:strict.length,range:[Math.min(...edges),Math.max(...edges)],unstableComparisons:lines.length-1,detected:bad.length}
 return {log:JSON.stringify(result)+'\n',sensitivity:lines.join('\n')+'\n'}
}
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
const read=f=>readFileSync(new URL(f,import.meta.url),'utf8').replaceAll('\r','')
const out=compare(read)
const {log,sensitivity}=testN(read,out)
for(const [name,value] of Object.entries({'compare.tsv':out,'sensitivity.tsv':sensitivity,'compare-check.txt':log})){
  if(value!==read(name))throw Error(name)
}
const extra=compare(read,true)
if(process.argv[2]==='extra.tsv')process.stdout.write(extra)
else if(!process.argv[2]){
 if(read('extra.tsv')!==extra)throw Error('extra.tsv')
 for(const s of [out,extra]){
   let rows=s.trim().split('\n').slice(1).map(x=>x.split('\t'))
   let pass=rows.filter(a=>a.slice(-4,-1).every(v=>v==='да'))
   let unique=new Set(pass.map(r=>r.slice(3,9).join('|')))
   console.log(rows.length,pass.length,unique.size,pass.filter(a=>a.at(-1)==='да').map(a=>a.slice(0,3)))
 }
 console.log(log.trimEnd())
}

function restart(table){
 const data=table.trim().split('\n').slice(1).map(x=>x.split('\t')).filter(r=>r[1]==='первая встречная')
 const pass=data.filter(a=>[9,10,12].every(i=>a[i]==='да'))
 if(data.length!==16||pass.length!==12||new Set(pass.map(a=>a.slice(3,8).join('|'))).size!==7)throw Error('fixed')
 const result=[['перенос','признак','J','F0','F1','M','A','Y','рисунок_счёта']]
 for(let row of data){
   const tracks=row.slice(3,9).map(cell=>{
     // Signed displacement from the first. Subtract old origin on a failed comparison.
     let base=0,counts=[1]
     for(let v of cell.split(',').map(Number)){
       if(!Number.isFinite(v))throw Error('coordinate')
       if(v>base)counts.push(counts.at(-1)+1)
       else {base=v;counts.push(1)}
     }
     return counts.join(',')
   })
   const compatible=tracks.join('|')==='1,2,3|1,2,1|1,2,3|1,2,3|1,2,3|1,1,2,3'
   if(row[2]==='закрытие'&&!compatible)throw Error('restart')
   result.push([row[0],row[2],...tracks,compatible?'да':'нет'])
 }
 return result.map(r=>r.join('\t')).join('\n')+'\n'
}
const r=restart(extra)
if(process.argv[2]==='restart.tsv')process.stdout.write(r)
else if(!process.argv[2]&&read('restart.tsv')!==r)throw Error('restart.tsv')
const edges=read('sequence-edges.tsv').trim().split('\n')
let mutations=0
for(let i=1;i<edges.length;i++)for(let j=0;j<7;j++){
 const row=edges[i].split('\t');row[j]=String(+row[j]+1)
 const changed=edges.with(i,row.join('\t')).join('\n')+'\n'
 let caught=false
 try{compare(p=>p==='sequence-edges.tsv'?changed:read(p),true)}
 catch(e){if(e.message!=='edge input changed')throw e;caught=true}
 if(!caught)throw Error('edge revision')
 mutations++
}
if(mutations!==91)throw Error('mutations')
if(!process.argv[2])console.log('changed fields detected by digest',mutations)
