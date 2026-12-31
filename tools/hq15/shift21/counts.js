function audit(report,reader,watch,diff,roll,bottleneck,parts){
    const logs=[]
    function print(...x){logs.push(x.join(' '))}
    function need(t){if(!t)throw Error('audit precondition')}
    function ordered(s,...seq){
        let i=-1
        for(let text of seq){i=s.indexOf(text,i+1);need(i>=0)}
    }
    need(report.status==='candidate_read_back'&&report.version==='0.5.15-L1'&&!report.fresh)
    need(parts.length===378&&report.pictures===parts.reduce((a,r)=>a+r.Codex.shown.length,0))
    ordered(reader,'class Limit:', 'def _client(self,side):','if side not in self.ready:', 'self.take(side)', 'probe(side,exe)', 'self.ready[side]=exe')
    ordered(reader,'def probe(side,exe):','reply=request(side,exe,prompt,[img],folder)')
    ordered(reader,'def ask(', 'if cost is not None:cost.hits+=1','return checked','cost.miss(stage)','exe=limit.client(side)','limit.sheets.materialize(','for attempt in range(2):','limit.take(side,retry=', 'verified(request(', 'except RangeError as exc:', 'if attempt:raise','dump(path,dict(input=digest')
    ordered(reader,'limit.forecast=forecast(','watch.emit(\'estimate\',limit.forecast)','def worker(side):')
    ordered(watch,"elif kind=='used':","self.raw['calls']=args[0]","elif kind=='estimate':","self.raw['cache_hits']=args[0]['hits']")
    ordered(diff,"used=run.raw.setdefault('claude_new_calls',{})",'used[model]=used.get(model,0)+1','+        confirmed_opus(events)','raw=ev["result"].strip()')
    const levels=[38,5,1]
    for(let s of ['A','B'])need(roll.includes(s+' archived summary timestamps by level 38 + 5 + 1, no corresponding bodies'))
    const sideTotal=k=>parts.length+parts.filter(v=>v[k].zoom.length).length+levels.reduce((a,b)=>a+b)
    const a=sideTotal('Codex'),b=sideTotal('Claude Code')
    const tail=parts.slice(220)
    const groups=[tail.length,tail.filter(v=>v['Claude Code'].zoom.length).length,...levels]
    const saved=groups.reduce((a,b)=>a+b)
    need(bottleneck.startsWith('B only; '+saved+' writes vs '+report.calls+' calls; '+(saved-1)+' gaps'))
    need(Object.keys(report.claude_new_calls).length===1&&report.claude_new_calls['claude-opus-5-5']===report.calls)
    need(report.cache_hits===a+b-saved)
    print('records A B outside if only B active',a,b,a,b-saved)
    print('forecast hits',report.cache_hits,'matches outside',a+b-saved)
    print('tail board zoom roll0 roll1 roll2',...groups)
    print('confirmed B CLI responses',report.calls,'B records',saved)
    const probes=1,retries=report.calls-saved-probes
    need(retries===3&&retries<=saved)
    print('if one clean client, one lesson and no other writes: probes',probes,'retries',retries)
    const choose=(n,k)=>k===0?1:n<k?0:choose(n-1,k-1)*n/k
    const ways=choose(saved,retries)
    let distributions=0,total=0
    function assignments(i,left,w){
        if(i===groups.length){if(left===0){distributions++;total+=w}return}
        for(let k=0;k<=Math.min(left,groups[i]);k++)assignments(i+1,left-k,w*choose(groups[i],k))
    }
    assignments(0,retries,1)
    need(ways===total)
    print('possible counts by stage',distributions,'possible label subsets',ways)
    for(let j of [0,1,2]){
        let sizes=[groups[0],groups[1],groups[2]+groups[3]+groups[4]]
        print('all retries in',['boards','zooms','merges'][j],choose(sizes[j],retries),'subsets')
        sizes[j]+=retries
        need(probes+sizes.reduce((a,b)=>a+b)===report.calls)
    }
    const whole=report.seconds,review=report.review_time
    const start=report.stages.find(t=>t[0]==='Разбор урока')[1]
    const next=report.stages.find(t=>t[0]==='Передача в Штаб и проверка записи')[1]
    need(start<next&&review<=next-start&&next+report.send_time<=whole)
    print('seconds outside review', (whole-review).toFixed(6),'including before review',start.toFixed(3),
          'residual using stage timestamps',(next-start-review).toFixed(6),'transfer',report.send_time.toFixed(6),
          'unallocated tail using transfer stage timestamp',(whole-next-report.send_time).toFixed(6))
    print('Counters constrain totals only. Neither timing nor location of retries is measured.')
    return logs.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
    const fs=require('node:fs'),path=require('node:path')
    const [report,work,manifest,dir]=process.argv.slice(2)
    const read=file=>fs.readFileSync(file,'utf8')
    const parts=JSON.parse(read(manifest)).chunks.flatMap(k=>{
        if(!/^[0-9a-f]{64}$/.test(k))throw Error('key')
        return JSON.parse(read(path.join(dir,k+'.json')))
    })
    process.stdout.write(audit(JSON.parse(read(report)),read(path.join(work,'readers.py')),read(path.join(work,'watch.py')),
        read(path.join(__dirname,'../../hq14/opus.diff')),read(path.join(__dirname,'roll.txt')),read(path.join(__dirname,'bottleneck.txt')),parts))
}
