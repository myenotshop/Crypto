'use strict'
// Compare output statements to manifest fields. Do not decode images.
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


function run(read,digest,source,py){
  const check=(ok,label)=>{if(!ok)throw Error(label)}
  check(digest(source)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
  check(digest(py)==='bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7','reader')
  for(const s of ['anchors=set(result[','anchors.update(result[','extra=[x for x in shots if','batch,[],'])check(py.includes(s),'fields')
  const parts=frozen(read,digest)
  const summary=JSON.parse(read('meta.json')).summary
  const frameList=summary['Claude Code'].gaps.split('\n')[4]
  const intervals=[...frameList.matchAll(/(\d{6})–(\d{6})/g)].map(m=>m.slice(1).map(Number))
  check(intervals.length===5,'ranges')
  const out=[],print=(...x)=>out.push(x.join(' '))
  const map=new Map()
  for(const [i,p] of parts.entries()){
    check(JSON.stringify(p.Codex.shown)===JSON.stringify(p['Claude Code'].shown),'shown')
    for(const [f,t] of p.Codex.shown){
      check(!map.has(f)&&p.Codex.first<=f&&p.Codex.last>=f,'number')
      const item={f,t,i:i+1}
      for(const [j,key] of ['Codex','Claude Code'].entries()){
        const side=j?'B':'A',z=p[key].zoom
        item[side]=!z.length||z.includes(f)
        item[side+'z']=z.includes(f)
        item[side+'a']=p[key].anchors.includes(f)
      }
      map.set(f,item)
    }
    for(const s of ['Codex','Claude Code'])for(const id of [...p[s].anchors,...p[s].zoom])check(map.get(id)?.i===i+1,'owner')
  }
  const ids=[...map.values()]
  const count=(rows,k)=>rows.filter(x=>x[k]).length
  const line=rows=>[rows.length,...['Az','Bz','A','B','Aa','Ba'].map(k=>count(rows,k))]
  const tmp=line(ids)
  check(tmp[0]===16673&&tmp[1]===1501&&tmp[2]===1407,'sample')
  print('area shown zoomA zoomB terminalA terminalB anchorsA anchorsB')
  print('all',...tmp)
  const ranges=[]
  for(const [l,r] of intervals){
    const rows=ids.filter(v=>v.f>l&&v.f<r)
    ranges.push(...rows)
    print(l+'..'+r,...line(rows),'B terminal IDs',rows.filter(q=>q.B).map(q=>q.f).join(',')||'-')
  }
  check(new Set(ranges).size===ranges.length,'range overlap')
  print('strict interiors',...line(ranges))
  const stamps=[['B',1440,1620],['B',1975,2076],['A',5021,5053],['A',5548,5577],['A',5702,5780],['A',6360,6480]]
  for(const [key,a,b] of stamps){
    const rows=ids.filter(x=>x.t>=a*1000&&x.t<b*1000)
    print(key+'@'+a+'..'+b,...line(rows))
  }
  const stamp=s=>s.split(/[:,]/).map(Number).reduce((n,x,i)=>n*(i===3?1000:60)+x,0)
  const cues=source.trimEnd().split('\n\n').map(z=>{
    const [n,time]=z.split('\n')
    return [+n,...time.split(' --> ').map(stamp)]
  })
  const overlapping=cues.filter(([,l,r])=>l<5052000&&r>5032000)
  print('A SRT interval 5032..5052 s overlaps in ms',...overlapping.map(([i,l,r])=>i+'/'+Math.max(l,5032000)+'-'+Math.min(r,5052000)))
  print('adjacent SRT',cues.filter(([,l,r])=>l<5055000&&r>5028000).map(t=>t.join('/')).join(' '))
  for(const id of [134619,134620,215986,215987,216094,279208,279209,368408,368409,381719,411613]){
    const x=map.get(id)
    print(id,'part',x?.i||'-',...line(x?[x]:[]))
  }
  // A terminal zoom is a subset of overview slots. An anchor is not a proof of zoom membership.
  const other=ids.filter(x=>x.Ba&&!x.B)
  const reverse=ids.filter(x=>x.B&&!x.Ba)
  print('B anchor outside terminal',other.length,'terminal outside anchors',reverse.length)
  check(other.length&&reverse.length,'bad equivalence')
  check(!map.get(215987).B&&map.get(216094).B,'181')
  check(ranges.filter(x=>x.B).map(x=>x.f).join()==='350532','internal zoom')
  print('Manifest positions only. No statement about image bytes, visibility or speech quality.')
  return out.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,reader]=process.argv.slice(2)
  const read=f=>fs.readFileSync(f,'utf8')
  process.stdout.write(run(f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    s=>crypto.createHash('sha256').update(s).digest('hex'),read(srt),read(reader)))
}
