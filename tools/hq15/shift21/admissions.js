'use strict'
// Archival accounting and a model of the two counter publication orders.
const pins={
  "L1-50d9250a8ef049709218b1354a91fe1d.json": "d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b",
  "L1-9311e18f50a9436b9529d41503f8c688.json": "fd58cbdab5e63c45e86f9cff7814a5f5db8cacf108aa9c803174f8630e94f70a",
  "L1-9aa7129039fd46f392429424e1c54780.json": "bbd1850d78bf7d462502a1e680fe4154bf6ded6ed7a53472a55e5f7ce837567c",
  "L1-e04f0b781e4a4d618d3a1b80b09fd4ef.json": "ccee3b41075c0627062793e8d7536c2c327cd79052c0feeb6efe35c4f76b996c",
  "L1-e097a161fce14ec6b3536696c9c47045.json": "4faaffacb9112baaacddc55634d070e1a010063742d716f7ef57ab420d019121",
  "L1-fd376b74211740f0ba7013690f787733.json": "86dabc33737c183468ae4157600e17d894f92013a7ef1b0d325cea83dad138ff",
  "cache_result.json": "d42251a35999ae176976bcd123bfe9b6ffe562e8563b96f7df993997211f4dea",
  "opus.diff": "5f36e0d02bd28014d542b6e37594381051bc25b3900803f3737fc2fcf408b856",
  "budget.py": "14cb0c0050218308f73697ffd73d7f4edbdaed7334f8b7de6f3f3e89fbc1c262",
  "readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7",
  "watch.py": "2bf06dead57e4f4e9b9348a64e46cbce493352b8f5e71715f12acaccc0ad9687",
  "quick.py": "f5d914c83aa6f10cff4bb1b98c2ab3dd8281148d97cc07de9cd87d01b4ef8f86"
}

const assert=(ok,msg)=>{if(!ok)throw Error(msg)}
function audit(read,digest,fromV,lib){
  const parts=lib.frozen(fromV,digest)
  const data={}
  for(const [n,p] of Object.entries(pins)){
    data[n]=read(n)
    assert(digest(data[n])===p,n)
  }
  const get=n=>JSON.parse(data[n]),log=[],print=(...a)=>log.push(a.join(' '))
  const reports=Object.keys(data).filter(n=>n.startsWith('L1-')).map(get).sort((a,b)=>a.started_utc.localeCompare(b.started_utc))
  const before=(n,...parts)=>{
    let j=-1
    for(const s of parts){
      j=data[n].indexOf(s,j+1)
      assert(j!==-1,n+' order')
    }
  }
  before('budget.py','def take(','with self.cv:','self.used+=1','return self.used,self.cap')
  before('readers.py','def take(','used,cap=self.gate.take(',"watch.emit('used',used)")
  before('readers.py','def client(','with self.guards[side]:','if side not in self.ready:','self.take(side)','probe(side,exe)','self.ready[side]=exe')
  before('watch.py',"elif kind=='used':self.used=max(self.used,args[0])","emit('end',page,good,len(rows),limit.used)",'class Run:',"elif kind=='used':","self.raw['calls']=args[0]")
  before('quick.py','report,rows,limit=execute(home,*args)','run.raw.update(status=','run.flush()','publish_stats(hq.GitHub(),run.raw,run_id)')
  before('opus.diff','with run.lock:',"used=run.raw.setdefault('claude_new_calls',{})",'used[model]=used.get(model,0)+1')
  const cache=get('cache_result.json'),names=['Codex','Claude Code']
  assert(reports.length===6&&reports[5].status==='already_present'&&reports[5].calls===0,'sixth')
  let sum=0,newFiles=0,probes=0,other=0
  const trailing=[0,0],prefix=[0,0]
  print('run calls forecast prior A_new B_new completed_A completed_B carry_A carry_B probes_if_fresh remainder_if_exact')
  for(let i=0;i<5;i++){
    const r=reports[i],a=names.map(n=>cache.readers[n].runs[i])
    const saved=a[0].count+a[1].count
    assert(r.cache_hits===newFiles&&cache.saved_by_run[i]===saved,'forecast')
    const ready=a.map((x,j)=>{
      if(x.count>0){
        const last=x.last.match(/^(part|zoom)-(\d+)$/)
        trailing[j]=+(last?.[1]==='part')
      }
      prefix[j]+=x.count
      const side=names[j],done=r[side][0]
      const count=done+parts.slice(0,done).filter(z=>z[side].zoom.length).length+(done===378?44:0)
      assert(prefix[j]===count+trailing[j],'prefix size')
      if(trailing[j])assert(x.last==='part-'+done&&parts[done][side].zoom.length>0,'carry')
      return trailing[j]
    })
    const probe=a.filter(x=>x.count>0).length,remaining=r.calls-saved-probe
    assert(remaining>=0&&cache.unmatched_counter[i]===probe+remaining,'accounting')
    if(i>=3)assert(r.claude_new_calls['claude-opus-5-5']===r.calls,'B counter')
    print(i+1,r.calls,r.cache_hits,newFiles,...a.map(x=>x.count),...names.map(n=>r[n][0]),...ready,probe,remaining)
    sum+=r.calls;newFiles+=saved;probes+=probe;other+=remaining
  }
  print('reported, writes, probes conditional, remainder conditional',sum,newFiles,probes,other)
  assert(sum===1613&&newFiles===1595&&probes===8&&other===10,'total')
  // A small state space: each lane admits and then publishes one value.
  // Labels name their admission rank, not the worker identity.
  // Conditional on a fixed admission order, a publication may be delayed.
  function visit(n){
    let calls=0,bad=0
    const hist=Array(n+1).fill(0)
    function steps(used,pending,last,max){
      if(used===n&&pending.length===0){
        calls++;hist[last]++
        if(last!==n)bad++
        assert(max===n,'monotone publication')
        return
      }
      if(used<n)steps(used+1,[...pending,used+1],last,max)
      for(const k of pending)steps(used,pending.filter(x=>x!==k),k,Math.max(max,k))
    }
    steps(0,[],0,0)
    let paths=1,good=1
    for(let i=1;i<=n;i++){
      paths*=2*i-1
      // If the last publication belongs to the last admission, the first
      // admission may pair with any remaining position except the last.
      if(i>1)good*=2*i-2
    }
    assert(calls===paths&&bad===paths-good,'order enumeration')
    print('one admission each',n,'orders',calls,'final not maximum',bad,'by final',hist.slice(1).join(','))
  }
  for(let n=1;n<=7;n++)visit(n)
  function verify(steps){
    const active=new Map(),events=[]
    let counter=0
    for(const [side,action] of steps){
      if(action==='+'){
        assert(!active.has(side),'busy')
        active.set(side,++counter)
      }else{
        assert(active.has(side),'missing')
        events.push(active.get(side));active.delete(side)
      }
    }
    assert(!active.size,'incomplete')
    return [counter,events.at(-1),Math.max(...events)]
  }
  const one=verify(['A+','B+','B-','A-'])
  const two=verify(['A+','B+','B-','B+','B-','B+','B-','A-'])
  const serial=verify(['A+','A-','B+','B-'])
  assert(one.join()==='2,1,2'&&two.join()==='4,1,4'&&serial.join()==='2,2,2','counterexamples')
  print('gate, last, maximum',one.join(),two.join(),serial.join())
  for(const bad of [['A-'],['A+'],['B+','B+']]){
    let caught=false
    try{verify(bad)}catch{caught=true}
    assert(caught,'bad sequence')
  }
  print('Interleavings are possibilities, not observed orders. No historic counter is corrected.')
  return log.join('\n')+'\n'
}
if(typeof require==='function'&&require.main===module){
  const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
  const [reports,work,base,meta,chunks]=process.argv.slice(2)
  const read=n=>fs.readFileSync(path.join(n.startsWith('L1-')?reports:n==='budget.py'?base:
    n.endsWith('.py')?work:path.join(__dirname,'../../hq14'),n),'utf8')
  process.stdout.write(audit(read,s=>crypto.createHash('sha256').update(s).digest('hex'),
    f=>fs.readFileSync(f==='meta.json'?meta:path.join(chunks,f),'utf8'),require('./first_return.js')))
}
