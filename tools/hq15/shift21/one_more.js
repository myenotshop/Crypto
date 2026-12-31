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
function audit(parts,srt,summary){
    const {ranges,c}=windows(parts,srt)
    function requireValue(b){if(!b)throw Error('example changed')}
    const outputs=[]
    function log(...args){outputs.push(args.join(' '))}
    const keys={A:'Codex',B:'Claude Code'}
    const texts=[
        ['A',251,'rules','относятся к последующему объяснению №1507–1514'],
        ['B',251,'rules','после появления противоположной свечи'],
        ['A',252,'rules','с дополнительной «протилежною свічкою»'],
        ['B',252,'rules','считается признаком начала коррекции'],
        ['A',253,'observations','ещё одну «протилежну свічку»'],
        ['A',253,'rules','Наличие «протилежної свічки»'],
        ['A',253,'gaps','сколько противоположных свечей необходимо'],
        ['B',253,'rules','он ждёт ещё одну протилежну свічку'],
        ['B',253,'rules','считать одну встречную свечу завершённой коррекцией'],
        ['A',254,'rules','не устанавливает правило двух свечей'],
        ['B',254,'rules','ждать ещё одну протилежну свічку'],
        ['B',254,'rules','одной такой свечи ему «достатньо»'],
        ['A',255,'rules','появление ещё одной «протилежної свічки»'],
        ['B',255,'rules','Из соседних реплик (1508–1514)'],
        ['B',255,'rules','Её появление ему достаточно'],
        ['A',0,'gaps','В 01:16:02–01:16:13 принято одиночное встречное движение'],
        ['B',0,'rules','одна, две или три свечи (1422–1444, 1507–1513, 2118–2120)']
    ]
    requireValue(c[1507][2]==='І ще одна протилежна свічка.')
    requireValue(c[1510][2]==='Мені цього достатньо.')
    requireValue(c[1511][2]==='Є ось ця протилежна свічка.')
    requireValue(c[1514][2]==='Тобто свою точку Hover High.')
    const cut=(a,b)=>c.slice(1).flatMap(([x,y],i)=>x<b&&a<y?[i+1]:[])
    const hits=cut(4562000,4573000)
    log('A summary time to overlapping rows',hits.join(','))
    requireValue(hits.join()==='1507,1508,1509,1510,1511,1512')
    function rangesFor(a,b){
        const complete=[],partial=[]
        ranges.forEach(({lo,hi},j)=>{
            if(lo<=a&&hi>=b)complete.push(j+1)
            else if(lo<=b&&hi>=a)partial.push(j+1)
        })
        log(a,b,'full',complete.join(','),'partial',partial.join(','))
        return complete
    }
    const full=rangesFor(1507,1514)
    requireValue(full.join()==='251,252,253,254,255')
    rangesFor(1506,1522)
    for(let [s,j,field,text] of texts){
        const v=j?parts[j-1][keys[s]]:summary[keys[s]]
        const pieces=v[field].split(text)
        requireValue(pieces.length===2)
        const start=[...pieces[0]].length
        log(s,j||'summary',field,start,start+[...text].length)
    }
    for(let n of [800,1031,1507,2048,2051])requireValue(c[n][2].toLowerCase().includes('ще одн'))
    log('one more at',800,1031,1507,2048,2051)
    return outputs.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
    const fs=require('node:fs'),path=require('node:path')
    const [srt,manifest,dir]=process.argv.slice(2)
    const read=f=>fs.readFileSync(f,'utf8')
    const meta=JSON.parse(read(manifest))
    const parts=meta.chunks.flatMap(k=>{
        if(!/^[0-9a-f]{64}$/.test(k))throw Error('key')
        return JSON.parse(read(path.join(dir,k+'.json')))
    })
    process.stdout.write(audit(parts,read(srt),meta.summary))
}
