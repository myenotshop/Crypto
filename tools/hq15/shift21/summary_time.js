'use strict'
const extract=(z)=>{
 const toMs=x=>x.split(':').reduce((n,k)=>60*n+Number(k.replace(',','.')),0)*1000
 const A=[...z.Codex.observations.matchAll(/^([0-9:]+)–([0-9:,]+)\. /gm)].map(m=>m.slice(1).map(toMs))
 const B=[...z["Claude Code"].observations.matchAll(/^\d\) \d+–\d+ \(([0-9:]+)–([0-9:]+)\)/gm)].map(m=>m.slice(1).map(toMs))
 return {A,B}
}
function test(srt,read,digest,lib){
  const {frozen,context,check}=lib
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','source')
  const p=frozen(read,digest),s=JSON.parse(read('meta.json')).summary
  const list=context(srt,p).rows.slice(1),bands=extract(s)
  const printout=[],print=(...x)=>printout.push(x.join(' '))
  const table=['side\trow\tpart\tstart_ms\tend_ms\tstart_inside\tpositive_intersection\tcontained\tmiss_even_with_1s_padding\tpreexisting_section_B']
  const names={A:'Codex',B:'Claude Code'}
  const group=Array(2325).fill(null)
  const intervals=[...s['Claude Code'].observations.matchAll(/^\d\) (\d+)–(\d+) \(/gm)].map(z=>z.slice(1).map(Number))
  for(const pair of p){
    const side=pair['Claude Code']
    const choices=intervals.flatMap(([a,b],i)=>a<=side.first&&side.last<=b?[i+1]:[])
    check(choices.length===1,'B sections')
    for(const n of side.lines){check(group[n]===null,'duplicate');group[n]=choices[0]}
  }
  check(group[0]===null&&group.slice(1).every(Number.isInteger),'holes')
  const misses=[]
  const show=(L)=>L.length?L.join(','):'-'
  for(const [k,spans] of Object.entries(bands)){
    const miss=[[],[],[]],many=[[],[],[]],summary=s[names[k]].observations
    const ids=spans.map(()=>[[],[],[]])
    check(spans.length===(k==='A'?10:5)&&spans.every(([a,b],i)=>a<b&&(!i||a>=spans[i-1][1])),'boundaries')
    const cuts=summary.split('\n').map((row,i)=>row&&/^(?:\d\d:|\d\) )/.test(row)?i+1:0).filter(Boolean)
    check(cuts.length===spans.length,'addresses')
    print(k,'header line numbers',...cuts)
    const defects=[]
    for(const {n,l,r,part} of list){
      const modes=[[],[],[]]
      let pad=true
      spans.forEach(([a,b],j)=>{
        if(l<b+1000&&r>a-1000)pad=false
        const flags=[a<=l&&l<b,a<r&&l<b,a<=l&&r<=b]
        const overlap=Math.min(b,r)-Math.max(a,l)
        check(flags[1]===(overlap>0)&&flags[2]===(overlap===r-l),'intersection')
        flags.forEach((yes,h)=>{if(yes){modes[h].push(j+1);ids[j][h].push(n)}})
      })
      if(pad)defects.push(n)
      modes.forEach((v,j)=>{
        if(!v.length)miss[j].push(n)
        if(v.length>1)many[j].push(n)
      })
      if(modes.some(v=>v.length!==1)||k==='B'&&modes[0][0]!==group[n]){
        table.push([k,n,part+1,l,r,...modes.map(show),Number(pad),group[n]].join('\t'))
      }
      const partIds=p[part][names[k]].lines
      check(partIds.includes(n),'address')
    }
    for(let h=0;h<3;h++){
      const flat=ids.flatMap(group=>group[h])
      check(flat.length===2324-miss[h].length+many[h].length,'total')
      print(k,['start','intersect','whole'][h],'missing',miss[h].length,show(miss[h]),'multiple',many[h].length,show(many[h]))
    }
    print(k,'positive intersection still missing after +/- 1000 ms',show(defects))
    for(let h=0;h<3;h++){
      const need=list.map(({l,r})=>Math.min(...spans.map(([a,b])=>
        Math.max(0,...[[a-l,l-b+1],[a-r+1,l-b+1],[a-l,r-b]][h]))))
      const pad=Math.max(...need)
      const cover=d=>list.map(({l,r})=>spans.filter(([a,b])=>{
        const x=a-d,y=b+d
        return [x<=l&&l<y,Math.min(y,r)>Math.max(x,l),x<=l&&r<=y][h]
      }).length)
      let lo=-1,hi=30000
      while(hi-lo>1){
        const mid=Math.floor((lo+hi)/2)
        if(cover(mid).every(n=>n))hi=mid
        else lo=mid
      }
      const counts=cover(pad),failures=cover(pad-1).flatMap((n,i)=>n?[]:[i+1])
      check(hi===pad&&counts.every(n=>n>0)&&failures.length>0&&failures.join()===need.flatMap((n,i)=>n===pad?[i+1]:[]).join(),'minimum')
      print(k,['start','intersect','whole'][h],'minimum symmetric pad ms',pad,'last restored',show(failures),'multiple at threshold',counts.filter(n=>n>1).length)
    }
    misses.push(miss)
    if(k==='B'){
      const wrong=ids.flatMap((modes,j)=>modes[0].filter(n=>group[n]!==j+1))
      print(k,'assigned by start but in different archive section',show(wrong))
    }
  }
  for(let h=0;h<3;h++)print('common misses',h,show(misses[0][h].filter(n=>misses[1][h].includes(n))))
  check(misses.every(side=>side[0].includes(1140)&&!side[1].includes(1140)),'question')
  check(group[1140]===2&&group[1141]===3&&group[1544]===4,'B addresses')
  check(list[683].word==='High.'&&list[682].word.endsWith('Hover'),'split term')
  check(list[1543].word.includes('0,5')&&list[1544].word.includes('приблизно'),'approximate')
  check(misses[0][0].includes(1587)&&!misses[0][1].includes(1587),'sequence')
  print('Archived part memberships complete. Time bands are only labels, not source boundaries.')
  return [printout.join('\n')+'\n',table.join('\n')+'\n']
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks,mode]=process.argv.slice(2),read=f=>fs.readFileSync(f,'utf8')
  const out=test(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js'))
  process.stdout.write(out[mode==='table'?1:0])
}
