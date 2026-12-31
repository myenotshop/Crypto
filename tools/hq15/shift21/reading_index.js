'use strict'
// Read from a temporary checkout. Source subtitle file is an explicit argument.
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
  "gap30_review.md": "a363106e578d3689c804284efad730473350dc1df966f4829848c2e86cd127cf",
  "resume17.md": "c23b84badb33c3dc4d104c20722ffc289a3e03a68e0c82f6a783173b4ae3a166"
}
const spec=[["../shift17/reading18v2.md",9,25],["../shift17/reading19b.md",14,27],["../shift20/reading20.md",22,29],["../shift20/reading20b.md",7,8],["reading.md",6,19],["reading2.md",5,11],["reading3.md",12,28],["reading4.md",16,33]]
const corrections={
  "../shift17/README.md": {
    "25": "1 20 24-26 48-50 58 62-63 67-70 73-79 2324"
  },
  "reading4.md": {
    "9": "1371-1377",
    "10": "1643-1648",
    "11": "1697 1711-1714",
    "12": "2126-2127 1443 2036-2055"
  },
  "reading5.md": {
    "7": "1124-1134",
    "8": "1639-1640",
    "9": "1181-1187",
    "13": "1691-1693",
    "14": "1695-1714",
    "15": "1589-1597 1663-1667",
    "16": "1775-1782",
    "17": "1933-1940",
    "21": "402-403",
    "22": "1451-1454",
    "23": "1185-1187",
    "24": "991 993 1051-1052 1495 1510"
  },
  "reading6.md": {
    "7": "2117-2120 2126-2127 1422-1427",
    "8": "1423 2045-2055",
    "9": "941-942 1965-1967",
    "10": "1233",
    "11": "1397-1409 1159-1165 1589-1592 1566-1567 1780-1782 1195-1205 1595 1664",
    "12": "1493 733-736 753-755",
    "13": "1544-1552 1453",
    "17": "1930-1940 1746-1750 1526-1530",
    "18": "1702-1709 658-660 1943-1949",
    "24": "354-358",
    "25": "472",
    "26": "530-534",
    "27": "559-562",
    "28": "1020",
    "29": "1321-1340 747-750 812-815"
  },
  "gap30_review.md": {
    "7": "2017-2068",
    "9": "2018-2028",
    "10": "2036-2055",
    "11": "2056-2068",
    "17": "623-625",
    "18": "619-623",
    "19": "631-634",
    "25": "2092-2115",
    "29": "2299-2306",
    "30": "2287-2308"
  },
  "resume17.md": {
    "12": "2117-2120 2150-2151",
    "16": "2117-2127 2131-2151",
    "22": "619-625 631-632",
    "23": "1643-1648",
    "24": "2126-2127 1441-1444 2036-2055 2084-2091",
    "25": "2166-2168"
  }
}
const more=["questions.md","edges.md","pronoun.md","estimates.md","scope.md","one_more.md","senses.md","wick.md","gaps_read.md","summary_time.md"]
const selections=(spec,read)=>{
 let a=[];for(let [f,l,h] of spec){let lines=read(f).split('\n');for(let i=l;i<=h;i++){
 let s=lines[i-1];let m=s.match(/^(?:\| |\- \[x\] №)(\d+)–(\d+)(?: и №(\d+)–(\d+))?/)
 if(!m)throw Error(s);a.push([+m[1],+m[2],f,i]);if(m[3])a.push([+m[3],+m[4],f,i])
 }}return a
}
function check(ok,msg){if(!ok)throw Error(msg)}
function index(read,digest){
 const raw=new Map()
 for(const [file,hash] of Object.entries(pins)){
  const s=read(file)
  check(typeof s==='string'&&digest(s)===hash,'input '+file)
  raw.set(file,s)
 }
 const body=f=>raw.get(f)
 const entries=body('lesson.srt').trimEnd().split('\n\n')
 check(entries.length===2324,'count')
 const rows=entries.map((block,i)=>{
   const [s,stamp,...words]=block.split('\n')
   check(+s===i+1 && words.length>0 && stamp.includes(' --> '),'SRT')
   return {n:i+1,stamp,words:words.join('\n'),primary:[],review:[],mention:[]}
 })
 const ranges=selections(spec,body)
 const links=new Map()
 function add(a,b,f,line,tag){
   const id=f+'#L'+line, bytes=body(f).split('\n')[line-1]
   check(bytes&&a>=1&&b<=2324&&a<=b&&Number.isInteger(a)&&Number.isInteger(b),id)
   links.set(id,bytes)
   for(let n=a;n<=b;n++){
     const col=rows[n-1][tag]
     if(!col.includes(id))col.push(id)
   }
 }
 for(const [a,b,f,i] of ranges)add(a,b,f,i,'primary')
 const missing=rows.filter(x=>!x.primary.length).map(x=>x.n)
 const notes=body('early_notes.tsv').trimEnd().split('\n').slice(1)
 const parse=x=>{const [a,b=a]=x.split('-').map(Number);check(a>0&&b>=a&&b<=2324,x);return [a,b]}
 notes.forEach((s,i)=>{
   const cols=s.split('\t'),[a,b,context]=cols
   check(cols.length===5&&cols.every(Boolean),'fields')
   const spans=context.split(',').map(parse)
   check(spans.some(([l,h])=>l<=+a&&h>=+b),'context')
   for(let n=+a;n<=+b;n++)check(!rows[n-1].primary.length,'overlap')
   add(+a,+b,'early_notes.tsv',i+2,'primary')
 })
 check(rows.every(x=>x.primary.length>0),'hole')
 for(const [file,list] of Object.entries(corrections))
   for(const [line,str] of Object.entries(list))
     for(const range of str.split(' '))add(...parse(range),file,+line,'review')
 for(const f of more)body(f).split('\n').forEach((s,i)=>{
   for(const m of s.matchAll(/№\s*(\d+)(?:[–-](\d+))?/gu))
    add(+m[1],+(m[2]||m[1]),f,i+1,'mention')
 })
 const fields=['primary','review','mention']
 function at(n){
   check(Number.isInteger(n)&&n>=1&&n<=rows.length,'cue')
   const {stamp,words}=rows[n-1]
   return {n,stamp,words,...Object.fromEntries(fields.map(k=>[k,rows[n-1][k].map(id=>[id,links.get(id)])]))}
 }
 const table=['n\tstamp\t'+fields.join('\t'),...rows.map(r=>[r.n,r.stamp,...fields.map(k=>r[k].join('|'))].join('\t'))].join('\n')+'\n'
 const count=Object.fromEntries(fields.map(k=>[k,{cues:rows.filter(x=>x[k].length).length,refs:rows.reduce((a,x)=>a+x[k].length,0),lines:new Set(rows.flatMap(x=>x[k])).size}]))
 return {at,table,stats:{sources:raw.size,ranges:ranges.length,added:notes.length,filled:missing.length,overlap:rows.filter(x=>x.primary.length>1).map(x=>x.n),count}}
}
function test(read,digest){
 const {at,table,stats}=index(read,digest)
 const rows=table.trimEnd().split('\n'), blocks=read('lesson.srt').trim().split('\n\n')
 for(let i=1;i<=2324;i++){
   const result=at(i),[n,stamp,...cells]=rows[i].split('\t')
   check([n,stamp,result.words].join('\n')===blocks[i-1]&&result.n===+n&&result.stamp===stamp,'verse')
   for(const [j,key] of ['primary','review','mention'].entries()){
     const ids=result[key].map(([id,stored])=>{
       const [path,line]=id.split('#L')
       check(stored===read(path).split('\n')[line-1],id)
       return id
     })
     check(ids.join('|')===(cells[j]||''),'column')
   }
 }
 for(const [cue,key,id] of [[2068,'review','gap30_review.md#L11'],[58,'review','../shift17/README.md#L25'],[402,'review','reading5.md#L21'],[749,'mention','wick.md'],[1645,'review','reading4.md#L10'],[2127,'review','reading6.md#L7'],[2287,'primary','reading4.md#L33'],[2324,'primary','reading4.md#L32']])check(at(cue)[key].some(x=>x[0].startsWith(id)),id)
 function rejects(fn){let bad=false;try{fn()}catch(e){bad=true}check(bad,'accepted')}
 for(const n of [0,-1,2325,1.5,'1'])rejects(()=>at(n))
 const cache=new Map()
 const cached=s=>{if(!cache.has(s))cache.set(s,digest(s));return cache.get(s)}
 for(const f of Object.keys(pins)){
   for(const value of [undefined,read(f)+' '])rejects(()=>index(s=>s===f?value:read(s),cached))
 }
 return JSON.stringify({...stats,reverse:2324,rejected:5+2*Object.keys(pins).length,tsv:digest(table)},null,2)+'\n'
}
module.exports={index,test}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [src,arg]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f==='lesson.srt'?src:path.resolve(__dirname,f),'utf8')
 const digest=s=>crypto.createHash('sha256').update(s).digest('hex')
 const out=arg==='test'?test(read,digest):arg==='table'?index(read,digest).table:JSON.stringify(index(read,digest).at(Number(arg)),null,2)+'\n'
 process.stdout.write(out)
}
