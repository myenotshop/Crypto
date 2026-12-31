function maps(parts){
    function ensure(t){if(!t)throw Error('invalid relation')}
    ensure(parts.length===378)
    const keys=['Codex','Claude Code']
    const perCue=Array.from({length:2325},()=>[[],[]])
    const seen=new Map(),photo=new Map(),detail=new Map()
    const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
    for(let [i,p] of parts.entries()){
        for(let field of ['lines','shown','first','last'])ensure(equal(p.Codex[field],p['Claude Code'][field]))
        for(let [f,t] of p.Codex.shown){
            ensure(!photo.has(f) && Number.isInteger(f) && Number.isInteger(t))
            photo.set(f,[i+1,t])
        }
        for(let [j,k] of keys.entries()){
            const row=p[k],mask=j+1
            for(let f of row.zoom){
                ensure(photo.get(f)?.[0]===i+1 && !((detail.get(f)||0)&mask))
                detail.set(f,(detail.get(f)||0)|mask)
            }
            const z=row.observations.split('Связи SRT → кадр (гипотезы): ')
            ensure(z.length<=2)
            if(z.length===1)continue
            ensure(/^\d+→\d+(, \d+→\d+)*$/.test(z[1]))
            for(let pair of z[1].split(', ')){
                let [n,f]=pair.split('→').map(Number)
                ensure(n>0&&n<=2324&&photo.get(f)?.[0]===i+1)
                const prev=seen.get(pair)||0
                ensure(!(prev&mask))
                seen.set(pair,prev|mask)
                perCue[n][j].push(f)
            }
        }
    }
    return {perCue,seen,photo,detail}
}
function audit(parts,srt){
    const {perCue,seen,photo,detail}=maps(parts)
    const lines=[]
    function ensure(t){if(!t)throw Error('failed reconciliation')}
    function print(...x){lines.push(x.join(' '))}
    const distribution=m=>[1,2,3].map(j=>[...m.values()].filter(t=>t===j).length)
    const [a,b,both]=distribution(seen)
    ensure(a+both===7430 && b+both===6208)
    print('masks A only, B only, A+B')
    print('pairs',a,b,both,'unique',seen.size)
    print('zoom photos',...distribution(detail),'unique',detail.size,'shown',photo.size)
    const parse=t=>{
        const m=/^(\d\d):(\d\d):(\d\d),(\d\d\d)$/.exec(t)
        ensure(m)
        return ((+m[1]*60 + +m[2])*60 + +m[3])*1000 + +m[4]
    }
    const times=[null,...srt.trim().split(/\r?\n\r?\n/).map((z,i)=>{
        const [n,line]=z.split(/\r?\n/)
        ensure(Number(n)===i+1)
        const t=line.split(' --> ').map(parse)
        ensure(t.length===2 && t[1]>t[0])
        return t
    })]
    ensure(times.length===perCue.length)
    const restored=Array.from({length:2325},()=>[[],[]])
    for(let [k,mask] of seen){
        const [n,f]=k.split('→').map(Number)
        for(let j of [0,1])if(mask&(j+1))restored[n][j].push(f)
    }
    const stats=new Map()
    const inc=(k,n=1)=>stats.set(k,(stats.get(k)||0)+n)
    for(let i=1;i<=2324;i++){
        const [lo,hi]=times[i]
        const [x,y]=perCue[i]
        for(let j of [0,1]){
            const r=restored[i][j].sort((a,b)=>a-b)
            ensure(JSON.stringify(r)===JSON.stringify(perCue[i][j]))
        }
        const common=x.filter(f=>y.includes(f))
        const within=f=>photo.get(f)[1]>=lo && photo.get(f)[1]<hi
        if(!x.length&&!y.length)inc('none')
        else if(!x.length)inc('only B')
        else if(!y.length)inc('only A')
        else if(!common.length){
            inc('both disjoint')
            if(x.some(within)&&y.some(within))inc('disjoint but both have a photo within')
        }else{
            inc('both intersect')
            if(x.length===common.length&&y.length===common.length)inc('identical nonempty sets')
            if(!common.some(within))inc('no shared photo within')
            inc('shared pairs within',common.filter(within).length)
            inc('shared pairs outside',common.filter(f=>!within(f)).length)
        }
        for(let tol of [0,100,250,500,1000]){
            const close=(f,k)=>Math.abs(photo.get(f)[1]-photo.get(k)[1])<=tol
            const loose=x.flatMap(f=>y.filter(k=>close(f,k)).map(k=>[f,k]))
            if(loose.length)inc('matched cues '+tol)
            if(loose.length&&!common.length)inc('added disjoint '+tol)
            if(loose.some(([f,k])=>within(f)!==within(k)))inc('cross boundary '+tol)
            if(loose.some(([f,k])=>photo.get(f)[0]!==photo.get(k)[0]))inc('cross part '+tol)
            if(loose.length>new Set(loose.map(z=>z[0])).size||loose.length>new Set(loose.map(z=>z[1])).size)inc('ambiguous '+tol)
        }
    }
    for(let [k,v] of [...stats].sort(([a],[b])=>a<b?-1:a>b?1:0))print(k,v)
    for(let i of [410,553,801,1125,1132,2088,2089,2090]){
        print('cue',i,...times[i])
        for(let [j,frames] of perCue[i].entries())print(j?'B':'A',frames.map(f=>[f,...photo.get(f)].join('/')).join(' ')||'-')
    }
    print('Rebuilt 4648 sorted lists. The masks recover final pairs only, not original order or text.')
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
