// Supplement to the selected L1 text references. No teaching or scoring.
const support=['1702-1704','742-743,1285-1286','1512-1517,2126-2129','1653-1654,1740-1753,1919-1940',
    '1711-1714,1833-1846','806-810,2156-2174','2084-2091,2172-2183','1531-1539,1711-1714',
    '409-420,1458-1465','1248-1260','51-54,157-160,630-634,773-785,1982-1994','990-1004,2296-2308']
function verify(srt,skills,refs,hash){
    function check(t){if(!t)throw Error('source alignment')}
    const raw=srt.trim().split(/\r?\n\r?\n/)
    check(raw.length===2324 && hash(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c')
    const table=skills.trimEnd().split(/\r?\n/).slice(1).map(s=>s.split('\t'))
    check(table.length===12&&refs.cards.length===12&&refs.ready===false&&refs.exam===false&&refs.training===false)
    const spans=[]
    for(let [i,v] of raw.entries()){
        const [n,t,...lines]=v.split(/\r?\n/)
        check(n===String(i+1)&&t.includes(' --> ')&&lines.length)
        if(!i||/[.!?…][»"')]*$/.test(raw[i-1].trim()))spans.push([])
        spans.at(-1).push(i+1)
    }
    function expand(s){
        let ids=[]
        for(let group of s.split(',')){
            const [lo,hi]=group.split('-').map(Number)
            check(lo>=1&&hi>=lo&&hi<=2324&&(!ids.length||lo>ids.at(-1)))
            for(let n=lo;n<=hi;n++)ids.push(n)
        }
        return ids
    }
    function short(ids){
        const result=[]
        for(let n of [...ids].sort((a,b)=>a-b)){
            if(result.length&&result.at(-1)[1]===n-1)result.at(-1)[1]=n
            else result.push([n,n])
        }
        return result.map(([a,b])=>a===b?String(a):a+'-'+b).join(',')||'-'
    }
    const out=['id\tprevious\tcuts\tcomplete_text\textra_context\tsupplement_count\ttotal']
    const previous=new Set(),whole=new Set(),newSources=new Set()
    let cuts=0,oldCount=0,total=0,completed=0
    for(let [j,fields] of table.entries()){
        const card=refs.cards[j]
        check(fields.length===7&&fields[0]===String(j+1)&&card.skill===j+1&&card.accepted===false)
        const before=expand(fields[5])
        check(card.reference_count===before.length&&hash(before.map(n=>raw[n-1]).join('\n\n'))===card.srt_digest)
        const base=new Set(before)
        const partial=spans.filter(g=>g.some(n=>base.has(n))&&!g.every(n=>base.has(n)))
        const finish=partial.flat().filter(n=>!base.has(n))
        const extra=expand(support[j])
        const all=new Set([...before,...finish,...extra])
        check(all.size===before.length+finish.length+extra.length)
        for(let n of before)previous.add(n)
        for(let n of [...before,...finish])whole.add(n)
        for(let n of all)newSources.add(n)
        check(!spans.some(g=>g.some(n=>all.has(n))&&!g.every(n=>all.has(n))))
        cuts+=partial.length
        completed+=finish.length
        oldCount+=before.length
        total+=all.size
        out.push([j+1,before.length,partial.length,short(finish),short(extra),all.size-before.length,all.size].join('\t'))
    }
    check(hash(skills)==='b3b6dc0112b0cfe690519eb6849aa44771ffec941f31a8ac1e6832eef01abb29'&&hash(JSON.stringify(refs))==='c94d83fc0d1228fb4fe520e600c093288338c3652d24407a2d1d9b34fd0f0e03')
    check(previous.size===refs.total_reference_cues&&previous.size===722&&cuts===9)
    check(whole.size===740&&newSources.size===915&&completed===20&&total===1027)
    out.push(['all',oldCount,cuts,'-','-',total-oldCount,total].join('\t'))
    return out.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
    const crypto=require('node:crypto'),fs=require('node:fs'),path=require('node:path')
    const [srt,hq14]=process.argv.slice(2)
    const read=p=>fs.readFileSync(p,'utf8')
    const hash=s=>crypto.createHash('sha256').update(s).digest('hex')
    process.stdout.write(verify(read(srt),read(path.join(hq14,'skills_l1.tsv')),JSON.parse(read(path.join(hq14,'references.json'))),hash))
}
