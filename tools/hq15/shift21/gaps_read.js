'use strict'
function analyze(srt,read,data,digest,lib){
  const {check,frozen,context}=lib
  check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','source')
  check(digest(data)==='7abb935903f916edaaddfc4c239d9da2977c5326591b613bc0fa856c1375b37e','notes')
  const parts=frozen(read,digest),{rows}=context(srt,parts)
  const {summary}=JSON.parse(read('meta.json'))
  const names={A:'Codex',B:'Claude Code'}
  const source=[],out=[],print=(...x)=>out.push(x.join(' '))
  for(const [side,key] of Object.entries(names)){
    const t=summary[key].gaps
    let n=0,count=0
    for(const [i,line] of t.split('\n').entries()){
      const end=n+[...line].length
      if(line){
        source.push([side+(i+1),String(n),String(end),line])
        count++
      }
      n=end+1
    }
    print(side,'lines',count,'codepoints',n-1)
  }
  const input=data.trimEnd().split('\n').slice(1).map(s=>s.split('\t'))
  const records=new Map(),counts=new Map(),selected=new Set()
  check(source.length===input.length&&source.length===30,'rows')
  for(const [i,s] of input.entries()){
    const [id,start,end,orig,action,addresses,note]=s
    check(s.length===7&&s.slice(0,4).every((z,j)=>z===source[i][j])&&note.length>0,'scope')
    const text=summary[names[id[0]]].gaps
    check([...text].slice(+start,+end).join('')===orig,'offset')
    counts.set(action,1+(counts.get(action)||0))
    const loc=new Set()
    if(addresses!=='-'){
      for(const spec of addresses.split(',')){
        const [a,b]=spec.split('-').map(Number)
        check(a>=1&&a<=b&&b<=2324,'range')
        for(let j=a;j<=b;j++){loc.add(j);selected.add(j)}
      }
    }
    records.set(id,loc)
  }
  print('counts',JSON.stringify(Object.fromEntries(counts)))
  print('with SRT',input.filter(s=>s[5]!=='-').length,'different cues',selected.size)
  const gap=rows[1680].l-rows[1679].r
  check(gap===20520,'gap length')
  print('SRT between 1679 and 1680 ms',rows[1679].r,rows[1680].l,gap)
  const checks=[
    ['B7',1931,'lover low','A330','gaps','Higher Low и Lower Low'],
    ['B7',1938,'lover low','B331','gaps','HL, LL и BOS, но это интерпретация'],
    ['B7',1457,'бору','B241','rules','вероятно, выход за BOS'],
    ['B7',1456,'вихід','B242','rules','«вихід бору», вероятно BOS'],
    ['B17',1875,'на саму нижчу точку тіні','A322','rules','на самый нижний конец её «тіні»'],
    ['B17',1875,'на саму нижчу точку тіні','B322','rules','на её самую нижнюю точку'],
    ['B29',1645,'lower high','A283','gaps','В SRT №1645'],
    ['B29',1647,'lower low','B283','rules','самая низкая точка между ними — HL'],
    ['B30',1547,'можна було переходити','A262','rules','возможность перейти с дневного графика'],
    ['B30',1548,'годинний ТФ','B262','rules','можно переходить на младший ТФ']
  ]
  for(const [id,n,words,part,field,phrase] of checks){
    const text=parts[+part.slice(1)-1][names[part[0]]][field]
    check(records.get(id).has(n)&&rows[n].word.includes(words)&&text.split(phrase).length===2,part)
    const start=[...text.slice(0,text.indexOf(phrase))].length
    print(id,n,part,field,start,start+[...phrase].length)
  }
  const literals=['край тіні','счёт не обнуля','после проторговки']
  check(literals.every(s=>summary['Claude Code'].rules.includes(s)),'other field')
  check(summary['Claude Code'].observations.includes('проторговка без обнуления счёта'),'other field')
  for(const [i,a] of source.entries()){
    const changed=input[i].slice(0,4)
    changed[3]=changed[3].slice(0,-1)+'#'
    check(!changed.every((x,j)=>x===a[j]),'one-char control')
  }
  print('30 one-character differences distinguished. No reassessment of images, audio or speakers.')
  return out.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [srt,meta,chunks]=process.argv.slice(2),read=f=>fs.readFileSync(f,'utf8')
  process.stdout.write(analyze(read(srt),f=>read(f==='meta.json'?meta:path.join(chunks,f)),
    read(path.join(__dirname,'gaps_read.tsv')),s=>crypto.createHash('sha256').update(s).digest('hex'),require('./first_return.js')))
}
