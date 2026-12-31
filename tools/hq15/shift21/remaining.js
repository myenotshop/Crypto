function audit(srt,original,newer,checkFile,digest){
    const check=b=>{if(!b)throw Error('changed source or note')}
    const cues=[null,...srt.trim().split(/\r?\n\r?\n/).map((v,i)=>{
        const [n,time,...content]=v.split(/\r?\n/)
        check(n===String(i+1)&&time.includes(' --> '))
        return content.join('\n')
    })]
    const parse=v=>v.trimEnd().split(/\r?\n/).slice(1).map(t=>t.split('\t'))
    const prior=parse(original),updates=parse(newer)
    let i=1,k=0
    const seen=new Set(),files=new Set(),contacts=new Set()
    const types={}
    for(let [j,row] of prior.entries()){
        const [a,b]=row[1].split('–').map(Number)
        check(row.length===7&&row[0]===String(j+1)&&a===i&&a<=b)
        i=b+1
        if(row[5]==='—')continue
        const v=updates[k++]
        check(v&&v.length===7&&v.every(x=>x.trim()))
        const [id,n,q,sp,kind,interpretation,ref]=v
        const anchor=Number(n)
        check(id===row[0]&&!seen.has(id)&&anchor>=a&&anchor<=b)
        seen.add(id)
        check(cues[anchor].includes(q)&&cues.slice(a,b+1).filter(t=>t.includes(q)).length===1)
        let prev=0,found=false
        for(let s of sp.split(',')){
            const [l,h]=s.split('-').map(Number)
            check(Number.isInteger(l)&&l>prev&&h>=l&&h<cues.length)
            for(let x=l;x<=h;x++)contacts.add(x)
            if(l<=anchor&&anchor<=h)found=true
            prev=h
        }
        check(found&&/^(?:\.\.\/shift20\/)?[a-z0-9_]+\.md$/.test(ref))
        files.add(ref)
        types[kind]=(types[kind]||0)+1
    }
    check(i===cues.length&&i===2325&&k===31&&k===updates.length&&prior.length===137)
    check(digest(srt)==='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c')
    check(digest(original)==='de0ecfb15b234342982c87f9472607f55841d502cd5ad34cdd008dc3ef457dc3'&&digest(newer)==='c47d9d013edeab224b6e8af17ac9a7a96f3b29d9ccede5d13c0056dd202da9ba')
    for(let f of files)check(checkFile(f))
    return ['episodes '+prior.length+' rows with explicit residual '+k,'support cue IDs '+contacts.size,
        'notes '+files.size,JSON.stringify(types),'No acceptance or activation changes.'].join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
    const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
    const read=f=>fs.readFileSync(f,'utf8')
    const local=f=>path.join(__dirname,f)
    process.stdout.write(audit(read(process.argv[2]),read(local('../../hq14/accept.tsv')),read(local('remaining.tsv')),
        f=>fs.statSync(local(f)).isFile(),s=>crypto.createHash('sha256').update(s).digest('hex')))
}
