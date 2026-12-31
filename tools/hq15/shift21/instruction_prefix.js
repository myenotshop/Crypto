function audit(parts,t,verifyTree=false){
    const ensure=b=>{if(!b)throw Error('instruction mismatch')}
    ensure(parts.length===378&&new Set(parts.map(p=>p.Codex.first)).size===378)
    const logs=[]
    function print(...x){logs.push(x.join(' '))}
    const size=s=>[...s].length
    function common(x,y){
        let j=0
        while(j<x.length&&x[j]===y[j])j++
        ensure(j<x.length&&j<y.length)
        return size(x.slice(0,j))
    }
    function variants(entry,kind){
        const bounds=t.bounds.replaceAll('{lo}',entry.first).replaceAll('{hi}',entry.last)
        const fixed=t.guide+t[kind]+t.links
        const old=bounds+fixed
        const reordered=fixed+'\n'+bounds.trimEnd()
        ensure(bounds.endsWith('\n')&&size(old)===size(reordered)&&old!==reordered)
        ensure(reordered.slice(fixed.length+1)+'\n'+reordered.slice(0,fixed.length)===old)
        return {old,reordered}
    }
    function profile(sequence){
        const sorted=sequence.slice().sort()
        let total=0,peak=0,allMin=Infinity,totalSize=0
        for(let [i,str] of sorted.entries()){
            totalSize+=size(str)
            if(!i)continue
            let n=common(str,sorted[i-1])
            total+=n
            peak=Math.max(peak,n)
            allMin=Math.min(allMin,n)
        }
        ensure(allMin===common(sorted[0],sorted.at(-1)))
        // Optional independent check for a runtime with enough memory.
        if(verifyTree){
            const root=new Map()
            let dupe=0,maximum=0
            for(let s of sequence.slice().reverse()){
                let prefix=root,n=0
                for(let c of s){
                    if(prefix.has(c))n++
                    else prefix.set(c,new Map())
                    prefix=prefix.get(c)
                }
                dupe+=n
                maximum=Math.max(maximum,n)
            }
            ensure(total===dupe&&maximum===peak)
        }
        return [totalSize,allMin,peak,total]
    }
    print('side firstPart mode count characters prefixAll prefixMax repeatedInTrie')
    for(let [side,key,start] of [['A','Codex',1],['B','Claude Code',1],['B','Claude Code',221]]){
        let boards=[],zooms=[]
        for(let p of parts.slice(start-1)){
            const v=p[key]
            ensure(v.first===p.Codex.first&&v.last===p.Codex.last)
            boards.push(variants(v,'board'))
            if(v.zoom.length)zooms.push(variants(v,'zoom'))
        }
        let records=boards.concat(zooms)
        for(let [label,seq] of [['board',boards],['zoom',zooms],['combined',records]]){
            for(let field of ['old','reordered']){
                const a=seq.map(e=>e[field])
                ensure(new Set(a).size===seq.length)
                print(side,start,label+'-'+field,a.length,...profile(a))
            }
        }
        ensure(zooms.length===(start===221?155:side==='A'?376:375))
        ensure(records.every(x=>!records.some(y=>x.old===y.reordered)))
    }
    print('Instructions only, excluding retries, attachments, CLI/system framing and lower-level tokens.')
    return logs.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
    const fs=require('node:fs'),path=require('node:path')
    const [template,manifest,dir]=process.argv.slice(2)
    const get=p=>JSON.parse(fs.readFileSync(p,'utf8'))
    const parts=get(manifest).chunks.flatMap(k=>{
        if(!/^[0-9a-f]{64}$/.test(k))throw Error('key')
        return get(path.join(dir,k+'.json'))
    })
    process.stdout.write(audit(parts,get(template),process.argv.includes('--tree')))
}
