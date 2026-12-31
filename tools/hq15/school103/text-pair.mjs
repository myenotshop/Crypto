// Read-only. Run in a UTF-8 checkout with LF. No use of a model or network.
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
const paths=[
  "курс-транскрипции/1. Лекція Структура ринку.srt",
  "курс-транскрипции/1. Лекція Структура ринку.txt",
  "tools/hq15/school61/evidence.json",
  "tools/hq15/school103/coverage.tsv",
  "учебная-база/видео-разборы/v2/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/37b3c3777e8009af4cb5dcbcbfe860940cb9b3569cdf6395645f556f3ebe4dab.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/80be669b77c9f86bd75f668a9fc401081bd6560bee6b3fa7809cd53552226583.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/dff894e4f113e2f0db294ac4f231a87ad188756a506fc5ce6959c30d1dcb1915.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/c3e5c9e9d3b68ca5c8be111be194f5eaa746a2be9592e5c26d1f6b67ab39a5bc.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/77e71ad32ff530dce975cf8387290df43fbeede987edc759f2c0930970fcd52b.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/e80971425aa41e2f0d107632fd44d4e02e62f5697e05bcf5f5dd6a452f640a15.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/2520967411a28de513c274b8d95e3380f68fe1909bb027f97777f76b28dcdb42.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/0fc5111c5c4625212cb625bdacda0cee184420ae3d73f9ec804ee8f47da55187.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/45d8fefbfe194ec7dfc08c10654b8e122fb9ac59098e6808e543ad02fd98075c.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/58251733f6836c5f1dabfeefff9359f7183ef181b362fdcd695c588593c0a98f.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/d7633738dad923aee2cecbb999b8a712421dd4f641f5267cd592762060b9d7bd.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/8f2f7c3b30ec323cda3a4b40dcfecdf10608f0cfe06d0c0706be0a7a184d959f.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/5af671f2207f198e2af82dd79a5af11bcd0b437bc732c4e34856ca404c53fa11.json",
  "учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/9e7f0252fc981a922898cf816b216a10283f038ab0d246d828bf21923c09723d.json",
  "tools/hq15/school103g/speech.tsv"
]
const expectedText='5d0cf4ab7f9f55e8639949576d26d6afe40854df041c5430a61443179af56858'
const sha=s=>createHash("sha256").update(s).digest("hex")
const get=p=>readFileSync(new URL(p,import.meta.url),'utf8')
function compare(files,sha){
  const [srt,txt,pins,clock,source,...chunks]=files.slice(0,-1)
  const teaching=files.at(-1).trimEnd().split("\n").slice(1).map(r=>r.split("\t"))
  const assert=(ok,msg)=>{if(!ok)throw Error(msg)}
  const t=x=>x.split(':').reduce((a,v)=>a*60+Number(v),0)*1000
  const stamp=x=>t(x.slice(0,-4))+Number(x.slice(-3))
  const manifest=JSON.parse(source)
  const rows=clock.trimEnd().split('\n').slice(1)
  const header=txt.slice(0,txt.indexOf('\n'))
  const footer=txt.split('\n').at(-1)
  assert(header.includes('TurboScribe')&&footer.includes('turboscribe.ai')&&header!==footer,'service')
  assert(srt.startsWith('1\n')&&srt.endsWith('\n')&&!srt.endsWith('\n\n')&&!srt.includes('\r'),'LF')
  const lines=srt.trimEnd().split('\n\n').map((block,i)=>{
    const [id,times,...parts]=block.split('\n')
    const [from,to]=times.split(' --> ').map(stamp)
    assert(+id===i+1&&from<to&&parts.length===1&&parts[0].trim()===parts[0],'SRT '+id)
    assert(rows[i].startsWith(id+'\t'+from+'\t'+to+'\t'),'clock '+id)
    let body=parts[0]
    if(!i){
      assert(body.startsWith(header+' '),'first')
      body=body.slice(header.length+1)
    }
    assert(body.length>0,'empty')
    return {n:i+1,from,to,body}
  })
  assert(lines.length===2324&&rows.length===lines.length&&manifest.cues===lines.length,'count')
  const words=x=>x.replace(/\s+/gu,' ').trim()
  const groups=[],paragraphs=[]
  const plain=txt.split('\n')
  for(let i=1;i<plain.length-1;i++){
    const raw=plain[i]
    if(!raw)continue
    const tag=raw.match(/^\(([\d:]+) - ([\d:]+)\)$/)
    if(tag){
      const from=t(tag[1]),to=t(tag[2])
      assert(from<=to&&(!groups.length||groups.at(-1).to<=from),'order '+(i+1))
      groups.push({n:groups.length+1,line:i+1,from,to,paras:[]})
    }else{
      const g=groups.at(-1)
      assert(g&&!raw.startsWith('('),'paragraph')
      const p={line:i+1,group:g.n,extra:g.paras.length>0,body:words(raw)}
      g.paras.push(p)
      paragraphs.push(p)
    }
  }
  assert(groups.length===416&&paragraphs.length===422&&groups.every(g=>g.paras.length),'inventory')
  // Keep all punctuation and case. Reconstruct each paragraph by consuming whole cues.
  const glue=[],map=[],extra=[]
  let cursor=0
  for(const p of paragraphs){
    let rebuilt=''
    p.first=cursor+1
    while(rebuilt!==p.body){
      assert(cursor<lines.length,'out of cues')
      const c=lines[cursor++]
      let join=''
      if(rebuilt){
        if(p.body.startsWith(rebuilt+' '+c.body))join=' '
        else{
          assert(p.body.startsWith(rebuilt+c.body),'text '+c.n)
          const a=lines[c.n-2]
          const left=a.body.split(' ').at(-1),right=c.body.split(' ')[0]
          glue.push([p.group,p.line,a.n,c.n,a.to,c.from,left,right,left+right])
        }
      }
      rebuilt+=join+c.body
      assert(p.body.startsWith(rebuilt),'start '+c.n)
      c.group=p.group
      c.para=p.line
      c.join=c.n===p.first?'абзац':join?'пробел':'слитно'
      map.push([c.n,c.from,c.to,p.group,p.line,c.join,p.extra?1:0])
    }
    p.last=cursor
    if(p.extra)extra.push([p.group,p.line,p.first,p.last])
  }
  assert(cursor===lines.length,'unused')
  assert(glue.length===12&&glue.every(r=>r[4]===r[5]),'glue')
  assert(extra.length===6&&map.filter(r=>r[6]).length===27,'continuations')
  const windows=[]
  for(const g of groups){
    const first=g.paras[0].first,last=g.paras.at(-1).last
    const a=g.a=lines[first-1].from,b=g.b=lines[last-1].to
    assert(Math.round(a/1000)*1000===g.from&&Math.round(b/1000)*1000===g.to,'rounding '+g.n)
    const inverse=lines.slice(first-1,last).map(c=>(c.join==='слитно'?'':' ')+c.body).join('').trim()
    assert(inverse===g.paras.map(p=>p.body).join(' '),'inverse '+g.n)
    windows.push([g.n,g.line,first,last,g.from,g.to,a,b,a-g.from,b-g.to,g.paras.length])
  }
  const bins={'00':0,'01':0,'10':0,'11':0},newCues=[]
  assert(teaching.length===lines.length,'teaching size')
  for(const [j,r] of map.entries()){
    const [id,a,b,src,cards]=teaching[j],old=rows[j].split('\t')
    assert(id===old[0]&&a===old[1]&&b===old[2]&&src&&cards,'teaching time '+id)
    const direct=cards==='-'?'0':'1'
    if(old[4]!==direct){
      assert(old[4]==='0'&&cards==='64,69','new roles '+id)
      newCues.push(id)
    }
    bins[old[3]+direct]++
    r.push(old[3],cards)
  }
  assert(newCues.join()==='1035,1036,1037,1038,1491,1492,1493,1494,1495,1496','new cues')
  assert(bins['11']===737&&bins['01']===507&&bins['10']===178&&bins['00']===902,'bins')
  const short=lines.map(x=>x.body).join('').replace(/\s/g,'')
  assert(short.length===67129&&short===paragraphs.map(x=>x.body).join('').replace(/\s/g,''),'letters')
  const pairs=chunks.flatMap(s=>JSON.parse(s))
  assert(pairs.length===378&&chunks.length===14&&manifest.chunks.length===14,'chunks')
  const changes=[],seen=new Set(),affected=new Set()
  let previous=-1,ri=0,ti=0,wi=0
  for(const [part,{Codex:a,'Claude Code':b}] of pairs.entries()){
    assert(JSON.stringify(a.shown)===JSON.stringify(b.shown),'paired times '+part)
    for(const [id,ms] of a.shown){
      assert(!seen.has(id)&&previous<ms,'frame '+id)
      previous=ms
      seen.add(id)
      while(ri<groups.length&&ms>=groups[ri].b)ri++
      while(ti<groups.length&&ms>=groups[ti].to)ti++
      while(wi<lines.length&&ms>=lines[wi].to)wi++
      const u=groups[ri],v=groups[ti],cue=lines[wi]
      const exact=u&&u.a<=ms?u.n:0,coarse=v&&v.from<=ms?v.n:0
      const spoken=cue&&cue.from<=ms?cue.n:0
      if(spoken)assert(cue.group===exact,'belongs '+id)
      if(exact===coarse)continue
      if(exact)affected.add(exact)
      if(coarse)affected.add(coarse)
      const z=(a.zoom.includes(id)?'A':'')+(b.zoom.includes(id)?'B':'')
      changes.push([id,ms,part,spoken||'-',exact||'-',coarse||'-',z||'-'])
    }
  }
  assert(seen.size===16673&&manifest.pictures===seen.size,'pictures')
  const dist=[changes.filter(r=>r[5]==='-').length,changes.filter(r=>r[4]==='-').length,
    changes.filter(r=>r[4]!=='-'&&r[5]!=='-').length,changes.filter(r=>r[6]==='AB').length]
  assert(changes.length===546&&affected.size===195&&dist.join()==='246,228,72,17','assignments')
  const normalized=srt.trim()+'\n\n'
  assert(normalized===srt+'\n','one LF')
  const reading=['группа_TXT\tот_мс\tдо_мс\tреплики_SRT\tтекст_для_поиска']
  for(const g of groups){
    const nums=g.paras.map(p=>p.first+'-'+p.last)
    const display=g.paras.map(p=>lines.slice(p.first-1,p.last).map(c=>(c.join==='пробел'?' ':'')+c.body).join('')).join(' ¶ ')
    reading.push([g.n,g.a,g.b,nums.join(','),display].join('\t'))
  }
  const digest=sha(srt)
  assert(digest===JSON.parse(pins).sources[paths[0]],'SRT fingerprint')
  assert(sha(normalized)===manifest.captions,'caption fingerprint')
  assert(sha(txt)===expectedText,'TXT fingerprint')
  assert(chunks.every((v,i)=>sha(v)===manifest.chunks[i]),'chunk fingerprint')
  const tab=(head,v)=>head+'\n'+v.map(x=>x.join('\t')).join('\n')+'\n'
  const log=['Тексты Л1 · сверка первой стороны. Единицы времени — миллисекунды.',
    'SHA-256 SRT '+digest,'SHA-256 SRT + LF '+manifest.captions,'SHA-256 TXT '+sha(txt),
    '103Г · обе подборки 737, только карта 507, только прежние навыки 178, вне обеих 902.',
    'Номера SRT '+map.length+' · группы TXT '+groups.length+' · абзацы '+paragraphs.length,
    'Символов без пробельных '+short.length+' · проверены пробелы внутри каждого абзаца, регистр и знаки.',
    'Все 832 границы совпали после округления. Сдвиг SRT минус TXT от '+Math.min(...windows.flatMap(x=>x.slice(8,10)))+' до '+Math.max(...windows.flatMap(x=>x.slice(8,10)))+'.',
    'Продолжения (группа, строка TXT, первый и последний SRT)',...extra.map(r=>r.join(' ')),
    'Испытание замены групповых границ. Различия в '+affected.size+' группах, '+changes.length+' отметок.',
    'Только точное окно, только целые секунды, разные группы, среди изменившихся с общим увеличением '+dist.join(' '),
    'Повторно звук и исходное видео не обрабатывались. Самостоятельный ответ ученика не проверялся.']
  return {
    'text-reading.tsv':reading.join('\n')+'\n',
    'text-cues.tsv':tab('SRT\tот_мс\tдо_мс\tгруппа_TXT\tстрока_TXT\tперед_репликой\tпродолжение_абзацем\tв_навыках\tкарточки_103Г',map),
    'text-groups.tsv':tab('группа\tстрока_метки\tпервый_SRT\tпоследний_SRT\tTXT_от\tTXT_до\tSRT_от\tSRT_до\tдельта_от\tдельта_до\tабзацев',windows),
    'text-joins.tsv':tab('группа\tстрока_TXT\tлевый_SRT\tправый_SRT\tконец\tначало\tслева\tсправа\tвместе',glue),
    'text-frames.tsv':tab('кадр\tмс\tчасть_от_0\tномер_SRT\tгруппа_по_SRT\tгруппа_по_TXT\tzoom',changes),
    'text-check.txt':log.join('\n')+'\n'
  }
}
function test(files,sha){
  const cache=new Map()
  function digest(s){
    if(!cache.has(s))cache.set(s,sha(s))
    return cache.get(s)
  }
  const result=compare(files,digest)
  const msg=[]
  function reject(name,fn,reason){
    try{fn()}catch(e){
      if(!e.message.includes(reason))throw e
      msg.push(name+' · отказ · '+e.message)
      return
    }
    throw Error('accepted '+name)
  }
  function change(name,index,source,other,reason){
    const data=files.slice()
    data[index]=data[index].replace(source,other)
    if(data[index]===files[index])throw Error('fixture '+name)
    reject(name,()=>compare(data,digest),reason)
  }
  change('Время без изменения слов',0,'00:00:00,470','00:00:00,471','clock 1')
  change('Копия номера',0,'\n2324\n','\n2323\n','SRT 2323')
  change('Число в SRT',0,',5, тобто 50%.',',6, тобто 50%.','text 436')
  change('Диапазон в TXT',1,'20-30% і піде без мене','20-80% і піде без мене','text 417')
  change('Отрицание',1,'ЧОЧ і БОС це те ж саме? Ні.','ЧОЧ і БОС це те ж саме? Так.','text 1834')
  change('Удаление абзаца',1,/^ЧОЧ і БОС – це різні речі\..*$/m,'','inventory')
  change('Две части шкалы',1,'4-годинна або денна зона.','4-годинна і денна зона.','text 1987')
  change('Округление последнего слова',1,'(1:54:17 - 1:54:17)','(1:54:16 - 1:54:17)','rounding 416')
  change('Вставка пробела внутри числа',1,'зону 0,5, тобто 50%','зону 0 ,5, тобто 50%','glue')
  change('Изменение отпечатка субтитров в манифесте',4,JSON.parse(files[4]).captions,'0'.repeat(64),'caption fingerprint')
  change('Заменить служебное окончание',1,'10 часов.)','100 часов.)','TXT fingerprint')
  change('Подмена точной границы',3,'1897\t5683720','1897\t5684000','clock 1897')
  change('Конец файла SRT',0,/\n$/,'','LF')
  change('Удалить уточнение карточки 69 у №1035',files.length-1,'1035\t3272000\t3275700\t74/1\t64,69','1035\t3272000\t3275700\t74/1\t64','new roles 1035')
  const verify=(name,value)=>{if(result[name]!==value)throw Error('output '+name)}
  for(const [name,a,b] of [
    ['text-frames.tsv','341031\t5683850\t326\t1897\t328\t327','341031\t5683850\t326\t1897\t327\t328'],
    ['text-joins.tsv','20-30%','20-80%'],
    ['text-cues.tsv','436\t1246260','436\t1246261'],
    ['text-reading.tsv','ЧОЧ і БОС – це різні речі.','ЧОЧ і БОС – це те ж саме.'],
    ['text-groups.tsv','416\t1260','416\t1259']
  ]){
    reject(name,()=>verify(name,result[name].replace(a,b)),'output')
  }
  result['text-check.txt']+='Подмены на отдельных копиях · '+msg.length+'\n'+msg.join('\n')+'\n'
  return result
}
const output=test(paths.map(p=>get('../../../'+p)),sha)
for(const [name,s] of Object.entries(output)){
  if(name==='text-reading.tsv')continue
  if(get(name)!==s)throw Error('Recheck '+name)
}
const option=process.argv.slice(2)
if(option.length>1||(option.length&&option[0]!=='--reading'))throw Error('Expected only --reading or no arguments')
process.stdout.write(output[option.length?'text-reading.tsv':'text-check.txt'])
