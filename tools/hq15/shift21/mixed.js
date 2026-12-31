function trace(parts,srt){
    function ensure(t){if(!t)throw Error('unexpected input')}
    const blocks=srt.trim().split(/\r?\n\r?\n/)
    ensure(blocks.length===2324 && parts.length===378)
    const cues=['',...blocks.map((b,i)=>{
        let [n,t,...words]=b.split(/\r?\n/)
        ensure(n===String(i+1) && t.includes(' --> ') && words.length)
        return words.join(' ').trim()
    })]
    const sets=['Codex','Claude Code'].map((k,side)=>{
        let pairs=parts.flatMap(p=>{
            let fields=p[k].observations.split('Связи SRT → кадр (гипотезы): ')
            ensure(fields.length<=2)
            if(fields.length===1)return []
            ensure(/^\d+→\d+(, \d+→\d+)*$/.test(fields[1]))
            return fields[1].split(', ').map(x=>Number(x.split('→')[0]))
        })
        ensure(pairs.length===[7430,6208][side] && pairs.every(n=>cues[n]))
        return new Set(pairs)
    })
    let union=new Set(sets.flatMap(x=>[...x]))
    ensure(union.size===1733)
    let rows=cues.map((t,n)=>n).slice(1)
    const terminates=n=>/[.!?…][»"')]*$/.test(cues[n])
    const spans=[]
    for(let n of rows){
        if(n===1||terminates(n-1))spans.push([])
        spans.at(-1).push(n)
    }
    const split=spans.filter(g=>g.some(n=>union.has(n)) && g.some(n=>!union.has(n)))
    const out=[]
    for(let g of spans){
        let kept=g.filter(n=>union.has(n))
        out.push({a:g[0],b:g.at(-1),kept,miss:g.filter(n=>!union.has(n)),body:g.map(n=>(union.has(n)?'':'*')+n+' '+cues[n]).join(' ')})
    }
    return {rows,spans,split,out,union,cues,sets}
}
function audit(parts,srt){
    const {rows,spans,union,cues,sets}=trace(parts,srt)
    const lines=[]
    const print=(...a)=>lines.push(a.join(' '))
    for (let [key,active] of [['A',sets[0]],['B',sets[1]],['both',new Set([...sets[0]].filter(n=>sets[1].has(n)))],['either',union]]){
        let complete=spans.filter(g=>g.every(n=>active.has(n)))
        let blank=spans.filter(g=>g.every(n=>!active.has(n)))
        let cut=spans.filter(g=>g.some(n=>active.has(n)) && g.some(n=>!active.has(n)))
        let missing=cut.flat().filter(n=>!active.has(n))
        let omitted=blank.flat()
        if(complete.length+blank.length+cut.length!==spans.length || active.size+missing.length+omitted.length!==rows.length)throw Error('partition')
        print(key,'cues',active.size,'groups',spans.length,'complete',complete.length,'mixed',cut.length,'empty',blank.length,'missing in mixed',missing.length,'missing in empty',omitted.length)
        if(key!=='either')continue
        if(cut.length!==23 || !missing.includes(2089) || !active.has(2090) || !missing.includes(1125) || !active.has(1132))throw Error('unexpected boundaries')
        for(let g of cut) print(g[0]+'–'+g.at(-1),'lost',g.filter(n=>!active.has(n)).join(','))
        for(let r of [0,1,2,3,4,5,10]){
            let near=new Set()
            for(let n of active)for(let m=Math.max(1,n-r);m<=Math.min(n+r,rows.length);m++)near.add(m)
            let holes=rows.filter(n=>!near.has(n))
            print('radius',r,'still missing',holes.length,'first',holes[0],'last',holes.at(-1),'in 2092-2115',holes.filter(n=>2092<=n&&n<=2115).length)
        }
        const first=[1124,1125,1126,1127],repeat=first.map(n=>n+7)
        if(!first.every((n,j)=>cues[n]===cues[repeat[j]])|| !repeat.every(n=>active.has(n)))throw Error('repeat')
        print('exact repeat',first.join(','),repeat.join(','))
    }
    return lines.join('\n')+'\n'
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
