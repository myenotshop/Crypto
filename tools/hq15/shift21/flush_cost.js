'use strict'
// Accounting on pinned paths, no file is written and no wait is simulated.
const pins={
  "L1-50d9250a8ef049709218b1354a91fe1d.json": "d7aec7f4fb69379627d2084f581df01af592ecab76c78c063785e893c1087c3b",
  "L1-9311e18f50a9436b9529d41503f8c688.json": "fd58cbdab5e63c45e86f9cff7814a5f5db8cacf108aa9c803174f8630e94f70a",
  "L1-9aa7129039fd46f392429424e1c54780.json": "bbd1850d78bf7d462502a1e680fe4154bf6ded6ed7a53472a55e5f7ce837567c",
  "L1-e04f0b781e4a4d618d3a1b80b09fd4ef.json": "ccee3b41075c0627062793e8d7536c2c327cd79052c0feeb6efe35c4f76b996c",
  "L1-e097a161fce14ec6b3536696c9c47045.json": "4faaffacb9112baaacddc55634d070e1a010063742d716f7ef57ab420d019121",
  "L1-fd376b74211740f0ba7013690f787733.json": "86dabc33737c183468ae4157600e17d894f92013a7ef1b0d325cea83dad138ff",
  "cache_result.json": "d42251a35999ae176976bcd123bfe9b6ffe562e8563b96f7df993997211f4dea",
  "opus.diff": "5f36e0d02bd28014d542b6e37594381051bc25b3900803f3737fc2fcf408b856",
  "engine.py": "fda6ac0dbcd87e006f59816069f40412c900163b3f65f7531b0b8b7953e7f7a1",
  "readers.py": "bf06201debba01f15dd27bff185b600e41c6a7e150ed6b5547988b01254722d7",
  "watch.py": "2bf06dead57e4f4e9b9348a64e46cbce493352b8f5e71715f12acaccc0ad9687",
  "quick.py": "f5d914c83aa6f10cff4bb1b98c2ab3dd8281148d97cc07de9cd87d01b4ef8f86"
}

const assert=(ok,m)=>{if(!ok)throw Error(m)}
function audit(read,digest){
 const data={},out=[]
 for(const [name,h] of Object.entries(pins)){
   const s=read(name)
   assert(digest(s)===h,name);data[name]=s
 }
 function seq(n,...strs){let i=0;for(const s of strs){
   const j=data[n].indexOf(s,i)
   assert(j>=i,s);i=j+s.length
 }}
 seq('quick.py',"watch.stage('Разбор урока')",'reading=time.monotonic()',"e['answers']=review(folder,m,limit)","e['review_time']=time.monotonic()-reading",'compare_links(')
 seq('watch.py','journal.record(kind,data)','def same_job','copy_context().run','class Run:',
   'def flush(', 'dump(self.path,self.raw)','def record(','with self.lock:',"elif kind=='used':",
   "elif kind=='side':","if not done and action not in ('Из кэша','Прочитано'):return",
   'self.raw[name]=[n,total,round(time.monotonic()-self.t,3)]',"elif kind=='estimate':",'else:return','self.flush()')
 seq('engine.py','def write(', 'f.write(raw)','f.flush()','os.fsync(f.fileno())','os.replace(tmp,path)','def dump(','write(path,json.dumps')
 seq('readers.py',"watch.emit('used',used)",'def review_one(','if cost is not None:cost.hits+=1',
   'dump(path,dict(input=digest','def read_part(','if cost is not None:',"progress['parts']+=1",
   "'Прочитано' if live.seen else 'Из кэша'","def forecast(","def review(","watch.emit('estimate',limit.forecast)",
   'def worker(',"'Готово',len(blocks),len(blocks),True","'Остановлено',progress['parts'],len(blocks),True",'watch.same_job(pool,worker,s)')
 seq('opus.diff','with run.lock:',"used=run.raw.setdefault('claude_new_calls',{})",'first=model not in used','if first:run.flush()')
 const reports=Object.keys(pins).filter(n=>n.startsWith('L1-')).map(n=>JSON.parse(data[n])).sort((a,b)=>a.started_utc.localeCompare(b.started_utc))
 const counts=JSON.parse(data['cache_result.json']).saved_by_run
 const log=(...a)=>out.push(a.join(' '))
 log('run progress used forecast ends firstModel reportWrites answerFiles both')
 const stats=[]
 for(const [i,r] of reports.entries()){
   assert(r.version==='0.5.15-L1','report')
   if(!('review_time' in r)){assert(i===5&&r.status==='already_present','last');continue}
   const names=['Codex','Claude Code']
   const steps=names.reduce((t,n)=>t+r[n][0],0)
   const models=Object.keys(r.claude_new_calls||{})
   const row=[steps,r.calls,1,names.length,models.length]
   const report=row.reduce((a,b)=>a+b)
   const list=['estimate']
   for(const side of names){
     list.push('start')
     for(let n=1;n<=r[side][0];n++)list.push('signal',n%2?'read':'cache')
     list.push('done')
   }
   for(let j=0;j<r.calls;j++)list.push('used')
   for(const m of models)for(let k=0;k<r.claude_new_calls[m];k++)list.push(k?'count':'first')
   const accepted=new Set(['estimate','read','cache','done','used','first'])
   assert(list.filter(k=>accepted.has(k)).length===report,'events')
   assert(!accepted.has('count')&&!accepted.has('signal')&&!accepted.has('start'),'extra')
   log(i+1,...row,report,counts[i],report+counts[i])
   stats.push([report,counts[i],report+counts[i]])
 }
 log('sum',...[0,1,2].map(k=>stats.reduce((s,x)=>s+x[k],0)))
 const r=reports[4],t=r.stages.find(x=>x[0]==='Разбор урока')[1]
 assert(r.status==='candidate_read_back'&&r.Codex[0]===378&&stats[4][0]===1121,'last')
 // Both recorded timestamps are rounded to the nearest ms.
 // Include stage checkpoint, estimate, every A part. Exclude the current A completion flush.
 const ms=Math.round(1000*(r.Codex[2]-t))+1,early=2+r.Codex[0],upper=ms/early
 assert(ms===29908&&early===380&&upper*early<=ms+1e-9&&(upper+0.001)*early>ms,'threshold')
 log('early count, upper elapsed ms, equal-duration upper ms',early,ms,upper.toFixed(6))
 log('all equal ms, report s, with answer writes s, ideal total seconds')
 for(const d of [1,5,10,50,upper]){
    const [journal,files,total]=stats[4]
    assert(Math.abs(journal*d+files*d-total*d)<1e-7,'sum')
    log(d.toFixed(6),(journal*d/1000).toFixed(6),(total*d/1000).toFixed(6),(r.seconds-total*d/1000).toFixed(6))
 }
 log('loss required per counted write for 1800s, ms',((r.seconds-1800)*1000/stats[4][2]).toFixed(3))
 // Same early constraint, different distributions later. Not timing estimates.
 const toy1=Array(early).fill(5),toy2=toy1.slice()
 toy2[0]+=1000;for(let i=1;i<=200;i++)toy2[i]-=5
 assert(toy2.every(t=>t>=0)&&Math.max(...toy2)>upper&&toy2.reduce((x,y)=>x+y)===toy1.reduce((x,y)=>x+y),'variable')
 log('Accounting assumes the selected code, complete events, exact admission counters and saved files. No measured cost.')
 return out.join('\n')+'\n'
}
module.exports={audit}
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
 const [reports,work]=process.argv.slice(2)
 const read=n=>fs.readFileSync(path.join(n.startsWith('L1-')?reports:n.endsWith('.py')?work:path.join(__dirname,'../../hq14'),n),'utf8')
 process.stdout.write(audit(read,s=>crypto.createHash('sha256').update(s).digest('hex')))
}
