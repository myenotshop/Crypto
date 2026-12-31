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
// L1 only. Curated exact spellings. Never edit the subtitle stream.
const pieces=[
    [130,'будь','-якої'],[162,'100','%'],[417,'20','-30%'],[436,'0',',5'],
    [642,'будь','-який'],[734,'будь','-який'],[925,'все','-таки'],
    [1749,'hover','-low'],[1814,'хавер','-хай'],[1987,'4','-годинна'],
    [2186,'об',"'єм"],[2192,'об',"'ємів"]
]
function audit(parts,srt){
    const {ranges,c}=windows(parts,srt)
    function check(t){if(!t)throw Error('token boundary')}
    const out=[]
    const show=(...x)=>out.push(x.join(' '))
    const candidates=c.flatMap((r,n)=>n>1&&/^[^\p{N}\p{L}]/u.test(r[2])?[n]:[])
    check(candidates.join()===[129,1701,1952,...pieces.map(p=>p[0])].sort((a,b)=>a-b).join())
    const core=n=>ranges.findIndex(r=>r.first<=n&&n<=r.last)+1
    function sliceAt(n,l,h){
        const chars=[...c[n][2]]
        check(Number.isInteger(l)&&Number.isInteger(h)&&0<=l&&l<h&&h<=chars.length)
        return chars.slice(l,h).join('')
    }
    const index=new Map()
    for(let [j,left,right] of pieces){
        const i=j-1,word=left+right
        check(c[i][1]===c[j][0])
        const end=[...c[i][2]].length
        const a=[i,end-[...left].length,end],b=[j,0,[...right].length]
        check(sliceAt(...a)===left&&sliceAt(...b)===right)
        check(!/[\p{L}\p{N}]/u.test([...c[i][2]][a[1]-1]||''))
        check(!/[\p{L}\p{N}]/u.test([...c[j][2]][b[2]]||''))
        if(!index.has(word))index.set(word,[])
        index.get(word).push([a,b])
        const partial=ranges.flatMap(({lo,hi},k)=>(lo===j||hi===i)?[k+1]:[])
        const both=ranges.flatMap(({lo,hi},k)=>lo<=i&&j<=hi?[k+1]:[])
        check(both.length)
        show(word,a.join(':'),b.join(':'),'parts',core(i),core(j),'windows',both.join(','),'partial',partial.join(',')||'-')
    }
    check(index.size===11&&index.get('будь-який').length===2)
    for(let [word,addresses] of index){
        for(let address of addresses)check(address.map(x=>sliceAt(...x)).join('')===word)
    }
    check(ranges[371].lo===2192 && parts[371]['Claude Code'].rules.includes('нужно индикатором'))
    check(parts[53]['Claude Code'].rules.includes('и только оттуда рассматривает лонг'))
    check(c[437][2].includes('наприклад')&&c[2191][2].startsWith('Якщо там взять, наприклад'))
    show('excluded',129,1701,1952,'word occurrences',pieces.length,'keys',index.size)
    return out.join('\n')+'\n'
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
