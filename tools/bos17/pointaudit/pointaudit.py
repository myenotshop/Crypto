#!/usr/bin/env python3
"""Offline audit. Run python3 pointaudit.py DATA_DIRECTORY [BOS17_DIRECTORY]."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import csv, hashlib, io, json, subprocess, sys, zipfile

data = Path(sys.argv[1])
root = (Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).resolve().parent.parent).resolve()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
archive = data/'BTCUSDT-1m-2026-10.zip'
snapshot = data/'now.json'
def require(cond,label):
    if not cond: raise ValueError(label)
for path,digest in [
    (archive,'da3ed73cd4316854f48567321752ddc53f976cc37c9ef1fa57c1230eb0e17fec'),

    (root/'round2/sim.cjs','ddab47dcfefaf20fdddba5a1d1a05df0b69435464b0a2e012442ca33a9b7535b'),
    (root/'check.cjs','86d4044acf438b978f9d5a109a540af969e006f81554436804b30a6eb8002a15')]:
    require(sha(path)==digest,'wrong snapshot '+str(path))
def parse(rows):
    b={f:[] for f in 'tohlcv'}
    for row in rows:
        require(int(row[6])==int(row[0])+59999 and int(row[0])%60000==0,'bar boundary')
        for field,raw in zip('tohlcv',row):
            b[field].append(int(raw)//1000 if field=='t' else float(raw))
    return b
with zipfile.ZipFile(archive) as z, z.open(archive.stem+'.csv') as f:
    rows=csv.reader(io.TextIOWrapper(f))
    require(next(rows)[0]=='open_time','CSV header')
    october=parse(rows)
require(len(october['t'])==44640 and october['t'][0]==1790812800,'month')

def aggregate(b,m):
    out={f:[] for f in 'tohlcv'}
    for i in range(0,len(b['t'])-m+1):
        if b['t'][i]%(60*m): continue
        for f,func in zip('tohlcv',(lambda s:s[0],lambda s:s[0],max,min,lambda s:s[-1],sum)):
            out[f].append(func(b[f][i:i+m]))
    return out

# Read only the pinned function in check.cjs, without running its pilot driver.
node=r"""
const fs=require('node:fs'), assert=require('node:assert/strict')
const sim=require('./round2/sim.cjs')
const ref=fs.readFileSync('check.cjs','utf8')
const original=Function(ref.slice(ref.indexOf('function protectedTest('),ref.indexOf('function protect(get)'))+';return protectedTest')()
const b=JSON.parse(fs.readFileSync(0,'utf8')), args=[b,'BTC',process.argv[1],'audit']
sim.validate(b,args[2])
let x=sim.protectedTest(...args),y=original(...args)
assert.deepEqual(x.counts,y.counts)
assert.deepEqual(x.events.map(({j,p,ref,goal,stop,...r})=>r),y.events)
const result = r=>({active:r.counts.active,keys:r.events.map(e=>[e.direction,e.p,e.j,e.ref,e.goal,e.stop])})
const code=sim.protectedTest.toString()
const variant=(a,z)=>{
  assert.equal(code.split(a).length,2)
  return result(Function('return ('+code.replace(a,z)+')')()(...args))
}
console.log(JSON.stringify({
  baseline:result(x),
  oldest:variant('activated.set(k+2,','if(!activated.has(k+2))activated.set(k+2,'),
  return:variant('&&close[k+2]>top[i]','&&(close[k+2]>top[i]||open[k+2]>top[i])')
}))
"""
def batch(b,tf):
    p=subprocess.run(['node','-e',node,tf],input=json.dumps(b),cwd=root,text=True,stdout=subprocess.PIPE,check=True)
    return json.loads(p.stdout)

def scan(b,variant='baseline'):
    # A bar is appended only after it closes. Neither future values nor final
    # series length are passed to the selection logic. A pending P survives
    # replacement of the active level if piercing occurred beforehand.
    events=[]; stats=Counter(); records=[]
    for s in (1,-1):
        h=[]; l=[]; o=[]; c=[]; lows=[]; pivots=[]
        used=set(); active=None; waiting=[]
        for t,(op,hi,lo,cl) in enumerate(zip(b['o'],b['h'],b['l'],b['c'])):
            h.append(hi if s==1 else -lo); l.append(lo if s==1 else -hi)
            o.append(s*op); c.append(s*cl)
            if t>=2:
                v=t-1
                if h[v-1]<h[v]>h[t] and lows:
                    a=lows[-1]
                    if min(l[a+1:v+1])>l[a]: pivots.append((v,a))
                if l[v-1]>l[v]<l[t]: lows.append(v)
            if active:
                at,i,a,m=active
                if t>at+48: active=None
                elif l[t]<l[m]:
                    waiting.append((t,max(h[i:t]),active))
                    active=None
            keep=[]
            for p,stop,(at,i,a,m) in waiting:
                if h[t]>=stop or l[t]<=l[a]: continue
                if c[t]<l[m]:
                    key=(-s,p,t,s*l[m],s*l[a],s*stop)
                    events.append(key); records.append((key,(a,i,m,at)))
                elif t-p<5: keep.append((p,stop,(at,i,a,m)))
            waiting=keep
            # Detect the first crossing k only once its third bar has closed.
            k=t-2
            pivots=[(i,a) for i,a in pivots if i>=k-48]
            candidates=[]
            for i,a in pivots:
                if k<i+2 or c[k]<=h[i] or c[k+1]<=h[i] or max(c[i+1:k])>h[i]: continue
                if c[t]<=h[i] and not (variant=='return' and o[t]>h[i]): continue
                m=min(range(i+1,k),key=l.__getitem__)
                if l[m]<=l[a] or l[m-1]<=l[m] or min(l[m+1:t+1])<=l[m]: continue
                candidates.append((t,i,a,m))
            if not candidates: continue
            stats['colliding_times']+=int(len(candidates)>1)
            stats['multiple_B']+=int(len({l[m] for _,_,_,m in candidates})>1)
            chosen=candidates[0] if variant=='oldest' else candidates[-1]
            if chosen[-1] in used: continue
            used.add(chosen[-1]); active=chosen
            stats['active']+=1
            stats['return_activations']+=int(c[t]<=h[chosen[1]])
            stats['flat_in_three']+=int(any(o[z]==c[z] for z in range(k,t+1)))
    return events,stats,records

def iso(t): return datetime.fromtimestamp(t,timezone.utc).isoformat()
def study(b,label,tf):
    n=len(b['t'])
    result=batch(b,tf)
    output=dict(data=label,tf=tf,bars=n,first=iso(b['t'][0]),last_open=iso(b['t'][-1]))
    base=None
    for how in ('baseline','oldest','return'):
        events,stats,details=scan(b,how)
        full=Counter(e for e in events if e[2]+12<n)
        row=dict(stats,full=full.total(),incomplete=len(events)-full.total())
        pinned=Counter(map(tuple,result[how]['keys']))
        require(result[how]['active']==stats['active'] and pinned==full,'source vs sequential mismatch '+how)
        row['mismatch']=0
        if how=='baseline':
            base=full
            current=[q for q in details if q[0][2]+12<n]
            row['delayed_close']=sum(v for e,v in full.items() if e[2]!=e[1])
        else:
            row['added']=(full-base).total(); row['removed']=(base-full).total()
            applied=Counter((e[0],e[1],e[2],e[3]) for e in full.elements())
            old=Counter((e[0],e[1],e[2],e[3]) for e in base.elements())
            row['added_levels']=(applied-old).total(); row['removed_levels']=(old-applied).total()
            for e,(a,i,m,at) in sorted(details,key=lambda item:item[0][2]):
                if e not in full or e in base: continue
                if how=='return' and e[0]*(b['c'][at]-b['l' if e[0]>0 else 'h'][i])<0: continue
                row['example']=dict(direction=e[0],P=iso(b['t'][e[1]]),C1=iso(b['t'][e[2]]),
                    pivot=iso(b['t'][i]),pivot_price=b['l' if e[0]>0 else 'h'][i],
                    activation_open=iso(b['t'][at]),activation_OC=[b['o'][at],b['c'][at]],
                    B=e[3],goal=e[4],stop=e[5])
                if how=='oldest':
                    for e2,(_,i2,_,at2) in current:
                        if e2[0]==e[0] and at2==at:
                            row['example']['baseline_pivot']=iso(b['t'][i2])
                            row['example']['baseline_B']=e2[3]
                break
        output[how]=row
    print(json.dumps(output,ensure_ascii=False))
for step,tf in [(1,'1m'),(3,'3m'),(15,'15m'),(60,'1h')]:
    study(aggregate(october,step),'Oct',tf)
if snapshot.exists():
    require(sha(snapshot)=='1be04c92287d14a416669cb5623dd1b0fcac07c8769b443d04e32e2675cbac6d','snapshot mismatch')
    study(parse(json.loads(snapshot.read_text())[:-1]),'now-minus-last','1m')
else:
    print("Optional now.json not supplied, snapshot skipped",file=sys.stderr)
