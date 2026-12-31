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
function audit(parts,srt){
    const {ranges,c}=windows(parts,srt)
    const check=b=>{if(!b)throw Error('inconsistent evidence')}
    check(ranges.reduce((a,r)=>a+r.hi-r.lo+1,0)===10588)
    const topics=[
        [161,162,100,'rules'],[472,472,70,'retracement'],[1030,1030,100,'abstain'],
        [1055,1055,99,'use'],[1186,1187,80,'structure'],[1217,1218,70,'questions'],
        [1453,1454,50,'range'],[2234,2235,100,'upload']
    ]
    const tokens=(s,num)=>[...s.matchAll(new RegExp('(?<![0-9.,])'+num+'\\s*%','gu'))].length
    const focus=[70,80,99,100]
    const result=[]
    let print=(...a)=>result.push(a.join(' '))
    let evidence=new Map()
    for(let [lo,hi,num,tag] of topics){
        let descriptors=[]
        const source=c.slice(lo,hi+1).map(z=>z[2]).join(' ')
        check(tokens(source,num)===1||source.includes('відсотків '+num+' '))
        for(let [i,r] of ranges.entries()){
            if(lo<r.lo||hi>r.hi)continue
            let fields=[]
            for(let [side,key] of [['A','Codex'],['B','Claude Code']]){
                const v=parts[i][key]
                let counts=['rules','observations','gaps'].map(k=>tokens(v[k],num))
                if(counts.some(Boolean))fields.push(side+counts.join('/'))
                evidence.set([num,i,side].join(),tag)
            }
            descriptors.push((i+1)+(r.first<=lo&&hi<=r.last?'*':'')+':'+(fields.join(',')||'-'))
        }
        print(tag,lo,hi,num,descriptors.join(' '))
    }
    let hits=0
    for(let [i,p] of parts.entries())for(let [side,key] of [['A','Codex'],['B','Claude Code']]){
        let v=p[key]
        for(let k of ['rules','observations','gaps'])for(let num of focus){
            const count=tokens(v[k],num)
            if(!count)continue
            hits+=count
            if(!evidence.has([num,i,side].join()))print('outside',num,i+1,side,k,count)
        }
    }
    print('literal hits for 70,80,99,100',hits)
    let phrases=[]
    for(let [i,p] of parts.entries())for(let [side,key] of [['A','Codex'],['B','Claude Code']]){
        for(let k of ['rules','observations','gaps'])if(p[key][k].includes('80% случаев'))phrases.push([i+1,side,k].join('/'))
    }
    print('exact editorial phrase',...phrases)
    check(phrases.join()===Array.from({length:5},(_,i)=>(187+i)+'/B/rules').join())
    check(parts[158]['Claude Code'].rules.includes('стопроцентным')&&parts[158].Codex.rules.includes('Категоричность реплики 1030'))
    print('159 A and B retain emphasis without literal digits plus sign')
    const words=/(?:^|[^\p{L}\p{N},.])(?:(?:70|80|99|100|семьдесят|восемьдесят|девяносто девять|сто)\s*(?:процент|відсот)|(?:семидесяти|восьмидесяти)процент)/giu
    const extra=[]
    for(let [i,p] of parts.entries())for(let [side,key] of [['A','Codex'],['B','Claude Code']]){
        for(let k of ['rules','observations','gaps'])for(let m of p[key][k].matchAll(words))extra.push([i+1,side,k].join('/'))
    }
    check(extra.join()==='159/B/rules,193/B/rules')
    print('additional word forms',...extra)
    check(ranges[185].hi===1186 && ranges[190].hi===1217)
    check(parts[192]['Claude Code'].rules.includes('около 70 процентов лишних вопросов'))
    check(parts[188]['Claude Code'].rules.includes('идеально структура не отрабатывает всегда'))
    return result.join('\n')+'\n'
}
if(typeof require==='function' && require.main===module){
    const fs=require('node:fs'),path=require('node:path')
    const [srt,manifest,dir]=process.argv.slice(2)
    const read=p=>fs.readFileSync(p,'utf8')
    const meta=JSON.parse(read(manifest))
    const parts=meta.chunks.flatMap(k=>{
        if(!/^[0-9a-f]{64}$/.test(k))throw Error('key')
        return JSON.parse(read(path.join(dir,k+'.json')))
    })
    process.stdout.write(audit(parts,read(srt)))
}
