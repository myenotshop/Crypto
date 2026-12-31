'use strict'
// Keep the verified base route table unchanged. A separate table records later changes.
const pins={
  "lesson.srt": "1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c",
  "early_notes.tsv": "4e145edc653632eca06d771d97385b7f6a0d6d7e01eeeb072616ffabe7bd92d6",
  "../shift17/reading18v2.md": "1a453fb9c55f9def1c913ab32b6a9cfc1f2d4648ecfa648e7d87f375322352d8",
  "../shift17/reading19b.md": "2bde40d4daf265a5694abe1c396bc7d902b47fcba487ad086582449e87384bc3",
  "../shift20/reading20.md": "530cede22c51ead05679773af41d0f6517152ed985904576a6d900a20c32250a",
  "../shift20/reading20b.md": "af2a8341623374b0fba81179d8e43ef569d8c03c07e531ad0b30ade6bcea54ba",
  "reading.md": "2045cd72885c60878346007d0b41765d6b2ff5061e7e05a11ccdf320e529da0a",
  "reading2.md": "7057ee5616842b3432a408cff02ed8d4a1d0e3ddc5c8b4df4123be12a04e5ae1",
  "reading3.md": "a55ca26aa52268159e477c27f5b15c4a2c8f109285d70358138ad2c23d27715e",
  "reading4.md": "ad656d547644f833d2ce53e8fb48b51b99620065fe014bf346f7afafb97e63f9",
  "../shift17/README.md": "f6160e783fb29a202195f6ace239278a1f5710dae92eaac2b0bb8a57ce2733e5",
  "reading5.md": "24355d457c76e78593a0f34c8a41188bda4bcada6e6479abe2062b550bcb524b",
  "reading6.md": "885630ad4af9da6cf437953aabb0805800d80af88f9b32c054dc3f6623e1e290",
  "questions.md": "1548897f1ebb27d2978de812b0e0236df71cf64a7a2ea7e48845691e4dfec48f",
  "edges.md": "7c105325bee3446b91236ceec61c67cdc8fed0bb32e814cc19462a12327b5e5b",
  "pronoun.md": "a57ab5e1733c97a4849610fd6111519c8be7aaa93f1d3e64b64a5086403075c3",
  "estimates.md": "af7e47df42e7e466582448cbec81b5bf18087f67041416902fc635490bee0c54",
  "scope.md": "68c132ffc316fb38d934f29315296c201d0643ac6ee99ba3c5050e6923ab4299",
  "one_more.md": "a2cea9bf73d8fc3a742bcdc99914425840964fbf69825617ebc56a058ed129a3",
  "senses.md": "44f80b315eff60f097bf681df923123fb21833c94115da07c7dc9fc313f45a61",
  "wick.md": "1fa4854e10ed4725e2e4aa47053daa5c00719c8c7b52f6980f2fd9df841d93ff",
  "gaps_read.md": "c1ac5bf98a5b9b8dd5cc6f106c482af7c726fbfa7c0e88f4a7cb0655444bf6ca",
  "summary_time.md": "2389c836cefc980fda2f174ac1f5b55fa6641b401334c6a2106c5ffdef2dfd18",
  "gap30_review.md": "a0c0341e23712568578dc1c5b4b2dc9a48f87104f5a83afa6f820dcd6d36b5f8",
  "resume17.md": "255b37d4e2ff0aadf2bf47898585154cd7a0cd1c571371bbc5ec3a76ddb38f09",
  "reading_index.tsv": "57a15cefb7bb4eb26e9cd7b976ef656ab5aa00d578c48a0abb05d70df6706f24",
  "exchange41.md": "90b432963b1da8f0daedc596ba6abb47680bef8ccc02bdcb915a77058d42a1b0",
  "amended_read.tsv": "8efd44613060d64f5a3f28b8b802a87be1da3023d30f00c7f8792ce7fac6aa76"
}

const check=(v,m)=>{if(!v)throw Error(m)}
function index(read,digest){
 const lines=new Map(),texts=new Map()
 for(const [path,key]of Object.entries(pins)){
   const body=read(path)
   check(typeof body==='string'&&digest(body)===key,'input '+path)
   lines.set(path,body.split('\n'));texts.set(path,body)
 }
 const table=texts.get('reading_index.tsv'),source=texts.get('lesson.srt').trimEnd().split('\n\n')
 const cells=table.replace(/\n$/,'').split('\n').slice(1)
 check(cells.length===2324&&source.length===2324,'count')
 const fields=['primary','review','mention']
 const base=cells.map((row,i)=>{
   const [n,stamp,...groups]=row.split('\t')
   const [id,time,...words]=source[i].split('\n')
   check(n===id&&+n===i+1&&stamp===time&&groups.length===3,'row '+n)
   const result={n:+n,stamp,words:words.join('\n')}
   for(const [j,s]of groups.entries()){
     result[fields[j]]=s?s.split('|').map(key=>{
       const [path,num]=key.split('#L'),text=lines.get(path)?.[num-1]
       check(!!text,key);return [key,text]
     }):[]
   }
   check(result.primary.length>0,'primary')
   return result
 })
 const extra=texts.get('amended_read.tsv')
 const attached=base.map(()=>[])
 const seen=new Set()
 for(const [i,line]of extra.trimEnd().split('\n').slice(1).entries()){
   const [name,num,spec,kind,before,reading]=line.split('\t')
   const path=name+'#L'+num,body=lines.get(name)?.[num-1]
   check(body&&reading&&!seen.has(path),'line '+path)
   seen.add(path)
   const changed=kind==='изменено'
   check(changed?(/^[a-f0-9]{64}$/.test(before)&&digest(body)!==before):
      (kind==='добавлено'&&before==='-'),'kind')
   const picked=new Set()
   for(const r of spec.split(',')){
     const [l,h=l]=r.split('-').map(Number)
     check(l>0&&l<=h&&h<=2324,'bounds')
     for(let n=l;n<=h;n++){
       check(!picked.has(n),'repeat');picked.add(n)
       attached[n-1].push({row:i+2,kind,path,reading,body})
     }
   }
   const previous=base.map(r=>fields.some(k=>r[k].some(([key])=>key===path)))
   check(previous.every((found,j)=>found===(changed&&picked.has(j+1))),'address '+path)
 }
 const at=n=>{
   check(Number.isInteger(n)&&n>=1&&n<=2324,'cue')
   const r=base[n-1]
   return {n,stamp:r.stamp,words:r.words,amendments:attached[n-1].map(x=>({...x})),
     ...Object.fromEntries(fields.map(k=>[k,r[k].map(a=>a.slice())]))}
 }
 return {table,extra,at}
}
function test(read,chunk,digest,bytes){
 const snapshots=new Map(),memo=new Map()
 const get=f=>{if(!snapshots.has(f))snapshots.set(f,read(f));return snapshots.get(f)}
 const hash=s=>{if(!memo.has(s))memo.set(s,digest(s));return memo.get(s)}
 const x=index(get,hash),rows=x.extra.trimEnd().split('\n').slice(1)
 const arc=require('./archive_query.js').prepare(get,chunk,hash,{index})
 const protocol=JSON.parse(arc.tests(bytes)),writer=arc.writer()
 const speech=get('lesson.srt').trimEnd().split('\n\n')
 let changed=0,added=0,present=0,addressCount=0,serialized=0,neg=0
 const retrace=new Map(),counts=[]
 for(let n=1;n<=2324;n++){
   const v=x.at(n)
   const raw=arc.at(n),json=JSON.stringify(raw)
   check(writer.emit(n)===json&&json.indexOf('\u0000')===-1,'serialization')
   serialized+=json.length
   check(JSON.stringify(v)===JSON.stringify(raw.source),'source')
   check(speech[n-1]===n+'\n'+v.stamp+'\n'+v.words,'verse')
   for(const col of ['primary','review','mention'])for(const [path,body] of v[col]){
     const [f,i]=path.split('#L')
     const parts=retrace.get(f)||get(f).split('\n')
     retrace.set(f,parts)
     check(body===parts[i-1],'reference')
     addressCount++
   }
   const selected=[]
   for(const [i,s]of rows.entries()){
     const [f,l,ranges,kind]=s.split('\t')
     if(!ranges.split(',').some(str=>{
       const p=str.split('-').map(Number)
       return p[0]<=n&&p.at(-1)>=n
     }))continue
     selected.push(i+2)
     const t=v.amendments.at(selected.length-1)
     check(t.row===i+2&&t.kind===kind&&t.path===f+'#L'+l&&t.body===get(f).split('\n')[l-1],'revision')
   }
   check(selected.length===v.amendments.length,'selection')
   if(!selected.length)continue
   present++
   const a=v.amendments.filter(w=>w.kind==='изменено').length,b=selected.length-a
   changed+=a;added+=b
   counts.push([n,a,b,selected.join(',')].join('\t'))
   v.amendments[0].body='';v.amendments.pop();v.primary[0][1]='changed'
   check(JSON.stringify(arc.at(n).source)===JSON.stringify(x.at(n))&&
     x.at(n).amendments[0].body&&JSON.stringify(arc.at(n))===json,'copy')
 }
 function rejects(fn){try{fn()}catch(e){neg++;return}throw Error('accepted')}
 for(const n of [0,2325,true,'2120',2.5])rejects(()=>x.at(n))
 for(const k of Object.keys(pins)){
   for(const v of [undefined,get(k)+' '])rejects(()=>index(f=>k===f?v:get(f),hash))
 }
 check(x.at(2120).amendments.some(r=>r.body.includes('Конец вопроса не установлен')),'question')
 check(x.at(1697).amendments.some(r=>r.path==='exchange41.md#L15'),'direction')
 const detail=['cue\treplaced\tadded\trows',...counts].join('\n')+'\n'
 return [JSON.stringify({pins:Object.keys(pins).length,rows:rows.length,present,changed,added,addressCount,
     rejected:neg,serialized,protocol,table:hash(detail)},null,2)+'\n',detail]
}
module.exports={index,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,mode]=process.argv.slice(2),file=f=>fs.readFileSync(f,'utf8')
 const read=f=>file(f==='lesson.srt'?srt:path.join(__dirname,f))
 const chunk=f=>file(f==='meta.json'?meta:path.join(chunks,f)),hash=s=>crypto.createHash('sha256').update(s).digest('hex')
 if(mode==='test'||mode==='table')process.stdout.write(test(read,chunk,hash,s=>Buffer.byteLength(s))[mode==='table'?1:0])
 else {
   const view=require('./archive_query.js').prepare(read,chunk,hash,{index})
   process.stdout.write(JSON.stringify(view.at(Number(mode)),null,2)+'\n')
 }
}
