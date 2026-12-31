function windows(parts,srt){
    const ensure=b=>{if(!b)throw Error('timeline')}
    const parse=t=>{
        const m=/^(\d\d):(\d\d):(\d\d),(\d\d\d)$/.exec(t)
        ensure(m)
        return ((+m[1]*60 + +m[2])*60 + +m[3])*1000 + +m[4]
    }
    let c=[null,...srt.trim().split(/\r?\n\r?\n/).map((z,i)=>{
        const [n,line,...words]=z.split(/\r?\n/)
        ensure(n===String(i+1))
        const t=line.split(' --> ').map(parse)
        ensure(t.length===2 && t[1]>t[0] && words.length)
        return [...t,words.join('\n')]
    })]
    ensure(c.length===2325&&parts.length===378)
    for(let n=2;n<c.length;n++)ensure(c[n][0]>=c[n-1][0] && c[n][1]>=c[n-1][1])
    let pos=1
    let ranges=parts.map(p=>{
        let {lines,shown}=p.Codex, b=p['Claude Code']
        ensure(JSON.stringify(lines)===JSON.stringify(b.lines)&&JSON.stringify(shown)===JSON.stringify(b.shown))
        let first=pos
        for(let n of lines)ensure(n===pos++)
        let left=1,right=c.length-1
        while(left<c.length && c[left][1]<shown[0][1]-30000)left++
        while(right>0 && c[right][0]>shown.at(-1)[1]+30000)right--
        return {lo:Math.max(1,Math.min(first-1,left)),hi:Math.min(c.length-1,Math.max(pos,right)),first,last:pos-1}
    })
    ensure(pos===2325)
    return {ranges,c}
}
const claims=[[38,"A",113,"r","Нельзя устанавливать универсальное требование о трёх свечах","754-758","P"],
[40,"B",117,"r","складывать свечи из разных эпизодов","788-808","E"],
[42,"A",125,"r","на любом таймфрейме обязательно нужны ровно три свечи","754-758,812-819","C"],
[59,"A",161,"r","нельзя автоматически распространять на злам вниз","1037-1038,1099-1102","C"],
[64,"A",180,"r","требования о трёх свечах преподаватель здесь не формулирует","1124-1127,1131-1144","C"],
[73,"B",202,"r","Из подписей схемы (не из речи)","1264-1269,1412-1413","C"],
[76,"A",213,"r","поэтому необходимая последовательность прерывается","1312-1318,1422-1425","C"],
[80,"B",226,"g","Неясно, требует ли преподаватель именно три свечи","754-758,1383-1386","P"],
[82,"B",232,"r","отсчёт сбрасывается и отметка не ставится","1416-1425","C"],
[83,"B",234,"r","Только после этого преподаватель «впевнено» отмечает максимум","1416-1425,1443-1446","E"],
[83,"B",235,"g","Две противоположные свечи из 1422–1425, подтвердившие новый максимум","1416-1425,1443-1446","E"],
[84,"B",240,"r","ожидалась бы локальная коррекция около 0,5","1451-1462","E"],
[84,"B",242,"r","ориентир — локальная коррекция и BOS","1451-1462","E"],
[85,"B",246,"r","даже если тень ушла ниже","1489-1496","E"],
[85,"B",247,"r","даже если тень ушла дальше","1489-1496","E"],
[85,"A",247,"r","Уход тени ниже уровня при формировании тела выше него допускается","1489-1496","E"],
[86,"B",250,"r","Тень ниже уровня закреп не отменяет","1489-1496","E"],
[86,"B",251,"r","даже если тень уходила ниже","1489-1496","E"],
[86,"B",252,"r","Если тень свечи ушла ниже уровня","1489-1496","E"],
[86,"A",251,"g","обязательное количество свечей для «закріпу» в данном фрагменте не установлены","754-758,1491-1496","P"],
[88,"A",257,"r","Обязательность ровно трёх свечей во всех ситуациях этим отрезком","754-758,1523-1527","C"],
[91,"A",268,"r","Универсальность такого количества свечей и дополнительные условия отмены здесь не установлены","754-758,1576-1580","C"],
[92,"A",272,"r","Обязательность трёх свечей для всех ситуаций не доказана","1099-1102,1582-1597","P"],
[93,"B",275,"r","так что «три» нельзя считать правилом","1443-1444,1603-1611,2036-2038","E"],
[95,"A",281,"r","третья здесь служит дополнительным подтверждением","754-758,1638-1643","E"],
[96,"A",284,"r","от lower high до нового confirm выбирали противоположный экстремум — lower low","1643-1653","C"],
[128,"B",358,"r","2121–2127: личное правило","1312-1314,2032-2044,2117-2127","C"],
[129,"B",365,"r","Где закрылась тень, значения не имеет","2161-2169","E"]]
function audit(parts,srt,attribution,matrix){
    const {ranges}=windows(parts,srt)
    const need=t=>{if(!t)throw Error('address or support')}
    const old=attribution.split('Все 21 заявленная ошибка\n')[1].split('\n\nИтог')[0].trim().split('\n').slice(1)
    need(old.length===21)
    const ids=new Map(old.map(x=>{
        let [id,,,status]=x.split('\t')
        return [Number(id),status.startsWith('ошибка:')?'E':status.startsWith('спор с П')?'P':'C']
    }))
    const flagged=matrix.trim().split('\n').slice(1).filter(x=>x.split(',')[3].startsWith('ошибка')).map(x=>+x.split(',')[0])
    need(JSON.stringify(flagged)===JSON.stringify([...ids.keys()]))
    need(JSON.stringify(flagged)===JSON.stringify([...new Set(claims.map(r=>r[0]))]))
    const out=['ID\tside\tpart\tstage\tfield\tstart\tend\tcore\twindow\tread\toutside\tgroup']
    const seen=new Set(),both=new Set()
    let full=0
    for(let [id,s,j,k,fragment,read,group] of claims){
        need((ids.get(id)===group)||(id===86&&s==='A'&&group==='P'&&ids.get(id)==='E'))
        const field=k==='r'?'rules':'gaps'
        const v=parts[j-1][s==='A'?'Codex':'Claude Code']
        const pieces=v[field].split(fragment)
        need(pieces.length===2 && !seen.has(s+j))
        seen.add(s+j)
        const left=[...pieces[0]].length,right=left+[...fragment].length
        need([...v[field]].slice(left,right).join('')===fragment)
        const {first,last,lo,hi}=ranges[j-1]
        const outside=[]
        const rr=read.split(',').map(z=>z.split('-').map(Number))
        let previous=0
        for(let [a,b] of rr){
            need(a>previous&&b>=a&&b<=2324)
            previous=b
            if(a<lo)outside.push([a,Math.min(b,lo-1)].join('-'))
            if(b>hi)outside.push([Math.max(a,hi+1),b].join('-'))
        }
        if(!outside.length)full++
        if(group!=='C')both.add(s+j)
        out.push([id,s,j,(v.zoom.length?'zoom-':'part-')+(j-1),field,left,right,first+'-'+last,lo+'-'+hi,read,outside.join(',')||'-',group].join('\t'))
    }
    need(seen.size===28&&both.size===18&&full>0&&full<seen.size)
    const target=parts[241]['Claude Code'].rules
    const hedged=target.indexOf('вероятно BOS')
    need(hedged>=0 && hedged<target.indexOf('ориентир — локальная коррекция и BOS'))
    need(parts[240]['Claude Code'].rules.includes('вероятно, выход за BOS'))
    need(!parts[239]['Claude Code'].rules.includes('вероятно, выход за BOS'))
    return out.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
    const fs=require('node:fs'),path=require('node:path')
    const [srt,manifest,dir,hq14]=process.argv.slice(2)
    const read=f=>fs.readFileSync(f,'utf8')
    const parts=JSON.parse(read(manifest)).chunks.flatMap(k=>{
        if(!/^[0-9a-f]{64}$/.test(k))throw Error('key')
        return JSON.parse(read(path.join(dir,k+'.json')))
    })
    process.stdout.write(audit(parts,read(srt),read(path.join(hq14,'attribution.txt')),read(path.join(hq14,'matrix.csv'))))
}
