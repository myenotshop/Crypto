'use strict'
// Reviewer evidence, not an acceptance record. SRT and answer strings remain unchanged.
function frozen(read,digest) {
  const meta=read('meta.json')
  if(digest(meta)!=='48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')throw Error('meta')
  const parts=JSON.parse(meta).chunks.flatMap(h=>{
    const body=read(h+'.json')
    if(digest(body)!==h)throw Error('chunk')
    return JSON.parse(body)
  })
  if(parts.length!==378)throw Error('size')
  return parts
}

function spans(srt,parts){
  const parse=z=>{const [h,m,s,ms]=z.split(/[:,]/).map(Number);return ((h*60+m)*60+s)*1000+ms}
  const cues=srt.trimEnd().split('\n\n').map((s,i)=>{
    const [id,time,...words]=s.split('\n'), [l,r]=time.split(' --> ').map(parse)
    if(+id!==i+1||!(r>l))throw Error('SRT')
    return [i+1,l,r,words.join(' ')]
  })
  if(cues.length!==2324)throw Error('size')
  let start=1
  const windows=parts.map(({Codex:p},j)=>{
    const line=p.lines,end=start+line.length-1
    if(line.some((n,i)=>n!==start+i))throw Error('line')
    const lo=p.shown[0][1]-30000,hi=p.shown.at(-1)[1]+30000
    const ids=cues.filter(([n,l,r])=>n>=start-1&&n<=end+1||l<=hi&&r>=lo).map(x=>x[0])
    if(ids.some((n,i)=>n!==ids[0]+i))throw Error('window')
    start=end+1
    return [ids[0],ids.at(-1)]
  })
  if(start!==2325||windows.reduce((n,[l,r])=>n+r-l+1,0)!==10588)throw Error('coverage')
  return {cues,windows}
}
const check=(ok,why)=>{if(!ok)throw Error(why)}
const equal=(x,y)=>JSON.stringify(x)===JSON.stringify(y)

// Freeze only the JSON objects built locally before sharing them with readers.
// A frozen shallow parent from outside is not evidence about descendants.
const known=new WeakSet()
function lock(x){
  if(x===null||typeof x!=='object'||known.has(x))return x
  for(const v of Object.values(x))lock(v)
  Object.freeze(x)
  known.add(x)
  return x
}
function prepare(read,srt,registry,digest){
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(registry)==='de0ecfb15b234342982c87f9472607f55841d502cd5ad34cdd008dc3ef457dc3','registry')
  const parts=frozen(read,digest),{cues,windows}=spans(srt,parts)
  for(const p of parts)check(equal(p.Codex.lines,p['Claude Code'].lines)&&equal(p.Codex.shown,p['Claude Code'].shown),'windows')
  const ref=registry.trimEnd().split('\n').map(x=>x.split('\t'))
  const field={'':'rules',g:'gaps',o:'observations'}
  const positive=s=>{check(/^[1-9][0-9]*$/.test(s),'integer');return Number(s)}
  const sides=['Codex','Claude Code']
  const raw=srt.trimEnd().split('\n\n')
  const encode=a=>a.join(',')||'-'
  const offset=(text,x)=>{
    check(x.trim()===x&&x.length>=5&&text.split(x).length===2,'excerpt '+x)
    const i=[...text.slice(0,text.indexOf(x))].length
    const j=i+[...x].length
    check(Array.from(text).slice(i,j).join('')===x,'offset')
    return [i,j]
  }
  function row(r,id){
    check(r.length===9&&r.every(Boolean)&&positive(r[0])===id&&id<=137,'row')
    const [n0,n1]=ref[id][1].split('–').map(Number),n=positive(r[1])
    check(n>=n0&&n<=n1&&ref[id][0]===r[0],'anchor')
    const ids=[]
    for(const range of r[2].split(',')){
      const fields=range.split('-')
      check(fields.length<=2,'range')
      const [a,b=a]=fields.map(positive)
      check(a<=b&&b<=2324&&(!ids.length||ids.at(-1)<a),'order')
      for(let z=a;z<=b;z++)ids.push(z)
    }
    check(ids.includes(n),'context')
    const samples=sides.map((name,i)=>{
      const [_,no,suffix]=r[3+2*i].match(/^(\d+)([go]?)$/)||[]
      const j=positive(no)-1
      check(j<378,'part')
      const [lo,hi]=windows[j],p=parts[j][name],key=field[suffix]
      check(lo<=n&&n<=hi,'access')
      const quote=r[4+2*i],text=p[key]
      const bounds=offset(text,quote)
      const missing=ids.filter(q=>q<lo||q>hi)
      return {name,part:j+1,key,quote,bounds,own:p.lines.includes(n),window:[lo,hi],missing}
    })
    check(['совпало','оговорка','шире','спорно','расхождение'].includes(r[7]),'state')
    return {id,episode:[n0,n1],n,stamp:raw[n-1].split('\n')[1],speech:cues[n-1][3],selected:ids,samples,
      state:r[7],reading:r[8]}
  }
  function test(tsv,from,to,mode){
    check(Number.isInteger(from)&&from>=1&&Number.isInteger(to)&&to<=137&&to>=from,'ids')
    const [header,...rows]=tsv.trimEnd().split('\n')
    check(header==='id\tcue\tread\tA\tquoteA\tB\tquoteB\tstate\treading'&&rows.length===to-from+1,'list')
    const list=rows.map((s,i)=>row(s.split('\t'),from+i))
    const address=['id\tcue\tstamp\twords\tA_pos\tA_owned\tA_window\tA_outside\tB_pos\tB_owned\tB_window\tB_outside']
    let rejected=0,total=0,absent=0,byState={},outside=0,owner=[0,0]
    function reject(fn){try{fn()}catch{rejected++;return}throw Error('accepted mutation')}
    for(const [i,z] of list.entries()){
      const s=rows[i].split('\t')
      address.push([z.id,z.n,z.stamp,z.speech,...z.samples.flatMap(x=>[x.bounds.join('-'),+x.own,x.window.join('-'),encode(x.missing)])].join('\t'))
      byState[z.state]=(byState[z.state]||0)+1
      total+=z.selected.length
      outside+=z.selected.filter(n=>n<z.episode[0]||n>z.episode[1]).length
      for(const [j,q] of z.samples.entries()){
        if(q.own)owner[j]++
        if(q.missing.length)absent++
        const x=parts[q.part-1][q.name][q.key]
        check(Array.from(x).slice(...q.bounds).join('')===s[4+j*2],'reverse')
        const bad=s.slice()
        bad[4+j*2]+='§'
        reject(()=>row(bad,z.id))
      }
      const edited=s.slice()
      edited[1]=String(z.episode[1]+1)
      reject(()=>row(edited,z.id))
      reject(()=>row(s,z.id+1))
      const passage=z.selected.map(n=>raw[n-1])
      const verify=t=>{check(t.length===z.selected.length&&t.every((s,j)=>raw[z.selected[j]-1]===s),'passage')}
      verify(passage)
      for(let j=0;j<passage.length;j++)reject(()=>verify(passage.filter((_,k)=>j!==k)))
    }
    if(mode==='table')return address.join('\n')+'\n'
    if(mode==='open')return lock(list.map(z=>({...z,source:z.selected.map(n=>raw[n-1]),records:z.samples.map(x=>parts[x.part-1][x.name])})))
    return JSON.stringify({from,to,anchors:list.length,quotes:list.length*2,owner,refs:total,outsideEpisode:outside,
      incompleteWindows:absent,byState,rejected,review:digest(tsv),address:digest(address.join('\n')+'\n')},null,2)+'\n'
  }
  return lock({test})
}
module.exports={prepare,lock}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [srt,meta,chunks,notes,a,b,mode]=process.argv.slice(2)
 const read=f=>fs.readFileSync(f,'utf8')
 const result=prepare(f=>read(f==='meta.json'?meta:path.join(chunks,f)),read(srt),read(path.join(__dirname,'../../hq14/accept.tsv')),
   s=>crypto.createHash('sha256').update(s).digest('hex')).test(read(notes),Number(a),Number(b),mode)
 process.stdout.write(mode==='open'?JSON.stringify(result)+'\n':result)
}
