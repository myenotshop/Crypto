function audit(parts,reader,roll){
    function ensure(t){if(!t)throw Error('forecast inputs')}
    for(let s of ['width=1 if cost is not None else limit.width','if cost is not None:cost.hits+=1','if cost is not None and any(note is None for note in notes):','if len(batch)==1:return batch[0]','if batch and (size+n>52000 or len(batch)>=10):'])ensure(reader.includes(s))
    const levels=[38,5,1]
    const out=[]
    function log(...a){out.push(a.join(' '))}
    const sum=x=>x.reduce((a,b)=>a+b,0)
    const all=[]
    function run(labels,missing){
        let hits=[],miss=[],active=new Set()
        function present(k){
            ensure(!active.has(k))
            active.add(k)
            if(missing.has(k)){miss.push(k);return false}
            hits.push(k)
            return true
        }
        let ready=labels.map(chain=>chain.every(present))
        let levelsRead=0
        for(let [stage,count] of levels.entries()){
            if(!ready.every(Boolean))break
            levelsRead++
            ready=Array.from({length:count},(_,i)=>present('roll-'+stage+'-'+i))
        }
        return {hits,miss,active,levelsRead}
    }
    for(let [s,k] of [['A','Codex'],['B','Claude Code']]){
        ensure(roll.includes(s+' archived summary timestamps by level 38 + 5 + 1, no corresponding bodies'))
        const chain=parts.map((p,i)=>['part-'+i,...(p[k].zoom.length?['zoom-'+i]:[])])
        const noteSize=parts.map(p=>[...JSON.stringify(Object.fromEntries(['first','last','rules','observations','gaps'].map(f=>[f,p[k][f]])))].length)
        const blocks=[]
        let current=[]
        for(let [i,n] of noteSize.entries()){
            if(current.length===10||sum(current.map(j=>noteSize[j]))+n>52000){blocks.push(current);current=[]}
            current.push(i)
        }
        if(current.length)blocks.push(current)
        ensure(blocks.length===38 && blocks.every((g,i)=>g.length===(i===37?8:10)))
        const full=run(chain,new Set()).hits
        ensure(full.length===(s==='A'?798:797))
        const hist=new Map()
        let before=0
        for(let missing of full){
            const {hits,miss,active}=run(chain,new Set([missing]))
            ensure(miss.length===1&&miss[0]===missing)
            const skipped=full.filter(v=>!active.has(v))
            const pos=chain.findIndex(g=>g.includes(missing))
            let cause,posCount=0
            if(pos!==-1){
                const child=missing.startsWith('part-')&&chain[pos].length===2
                cause=child?'overview with zoom':missing.startsWith('part-')?'overview alone':'zoom'
                ensure(skipped.length===44+Number(child))
                if(child)ensure(skipped[0]===chain[pos][1])
                posCount=blocks.filter(g=>g.at(-1)<pos&&g.length===10).length
                ensure(posCount===Math.floor(pos/10))
                before+=posCount
            }else{
                const depth=Number(missing.split('-')[1])
                cause='roll '+depth
                ensure(skipped.length===sum(levels.slice(depth+1)))
            }
            ensure(hits.length+miss.length+skipped.length===full.length)
            const h=[cause,'checked hits',hits.length,'uninspected existing',skipped.length].join(' ')
            hist.set(h,(hist.get(h)||0)+1)
        }
        log(s,'one missing old file among',full.length)
        for(let [h,n] of hist)log(h,'scenarios',n)
        log('sum complete ten-part groups before missing leaf across',chain.flat().length,'separate tests',before)
        all.push(full.length)
        if(s==='B'){
            const tail=new Set(chain.slice(220).map(g=>g[0]))
            const allTail=new Set([...tail,...chain.slice(220).flat(),...full.filter(k=>k.startsWith('roll-'))])
            let a=run(chain,tail),b=run(chain,allTail)
            ensure(JSON.stringify([a.hits,a.miss])===JSON.stringify([b.hits,b.miss]))
            ensure(allTail.size===357 && tail.size===158 && a.hits.length===440 && a.miss.length===158)
            log('same inspection when missing',tail.size,'or',allTail.size,'hits',a.hits.length,'miss',a.miss.length,'uninspected',full.length-a.active.size)
            log('unchanged responses only, possible new records',tail.size,allTail.size,'other old records reused',full.length-tail.size,full.length-allTail.size)
            // One probe, one or two calls per accepted new label, no failures left pending.
            const allowed=[]
            for(let n=tail.size;n<=allTail.size;n++)if(n+1<=361 && 361<=n*2+1)allowed.push(n)
            ensure(allowed[0]===180&&allowed.at(-1)===357)
            const unexamined=full.filter(k=>!a.active.has(k))
            ensure(unexamined.length===199)
            for(let n of allowed){
                const scope=new Set([...tail,...unexamined.slice(0,n-tail.size)])
                const c=run(chain,scope)
                ensure(scope.size===n && JSON.stringify([a.hits,a.miss])===JSON.stringify([c.hits,c.miss]))
                const repeated=[...scope].slice(0,360-n)
                ensure(scope.size+new Set(repeated).size+1===361)
            }
            log('constructed matching aggregate counts, distinct label totals',allowed.length)
            log('with 361 responses under the stated assumptions, labels',allowed[0],allowed.at(-1),'retries',360-allowed.at(-1),360-allowed[0])
            log('full lower groups before 221',blocks.filter(g=>g.at(-1)<220).length)
        }
    }
    log('individual omissions',sum(all),'absence only, no disk I/O or real service')
    return out.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
    const fs=require('node:fs'),path=require('node:path')
    const [reader,manifest,dir]=process.argv.slice(2)
    const read=p=>fs.readFileSync(p,'utf8')
    const parts=JSON.parse(read(manifest)).chunks.flatMap(k=>{
        if(!/^[0-9a-f]{64}$/.test(k))throw Error('key')
        return JSON.parse(read(path.join(dir,k+'.json')))
    })
    process.stdout.write(audit(parts,read(reader),read(path.join(__dirname,'roll.txt'))))
}
