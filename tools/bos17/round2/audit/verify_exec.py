"""Replay all round-2 decisions and fills with independent Python logic. Reads only local snapshots."""
import argparse, collections as co, json, math, statistics, subprocess
from itertools import product
from pathlib import Path
from verify_bos17 import read, resample, generate, COINS, TF, BLOCKS, expect

def choices(rows,e):
    d,j,u=e['dir'],e['j'],e['B']
    seq=[(d*x[1],d*x[4]) for x in rows[j:j+6]]
    b={}
    cc=[];bb=[];ww=[]
    for k,(o,c) in enumerate(seq):
        if c>u:cc.append(k)
        if max(o,c)>u and o!=c:bb.append(k)
        if min(o,c)>u and o!=c:ww.append(k)
        for tag,x in [('close',cc),('body',bb),('whole',ww)]:
            if len(x) not in (2,3) or x[-1]!=k:continue
            name=tag+str(len(x));b[name+'sum']=k
            if x==list(range(k+1)):b[name]=k
    if len(bb)>=3:
        if bb[2]-bb[0]>2:b['body3gap']=bb[2]
        if sum(i in cc for i in bb[:3])>=2:b['body3min2']=bb[2]
    if sum(i<3 for i in cc)>=2:b['majority']=2
    if 1 in cc:
        b['delay']=2
        if j>=20:
            med=statistics.median(abs(x[1]-x[4]) for x in rows[j-20:j])
            for ratio,key in [(1,'big1'),(1.5,'big15'),(2,'big2')]:
                if med>0 and min(c-o for o,c in seq[:2])>=ratio*med and all(c>o for o,c in seq[:2]):
                    b[key]=1
                    if 2 in cc:b[key+'third']=2
        if 2 not in cc and len(cc)>=3:b['retry']=cc[2]
    elif len(cc)>=2:b['close2gap']=cc[1]
    if 'body' in e['hits']:b['pilotBody']=e['hits']['body']
    return b

def fill(rows,e,lag,delay=0):
    j,end,d=e['j'],e['end'],e['dir']
    a,z=e['A'],e['stop']
    if lag is None:return {'why':'absent'}
    lag+=delay
    if lag>=end:return {'why':'past_'+e['term']}
    k=j+lag+1
    entry=rows[k][1]
    if not z<d*entry<a:return {'why':'gap'}
    final=j+min(end,12);row=rows[final]
    expect(k<=final,'future')
    # Underlying protected test has already supplied first touch; independently assign price and order.
    kind,price,best={
        'target':('goal',a,a), 'cancel':('stop',z,z), 'both':('ambiguous',z,a),
        'open':('time',d*row[4],d*row[4])
    }[e['term']]
    if d*row[1]<=z:kind,price,best='stopGap',d*row[1],d*row[1]
    elif d*row[1]>=a:kind,price,best='goalGap',a,a
    return dict(why='filled',kind=kind,entryIndex=k,endIndex=final,entry=entry,price=d*price,best=d*best,
                raw=10000*(price-d*entry)/entry,high=10000*(best-d*entry)/entry)

def run(rows,rules,stats,delay=0,evs=None):
    if evs is None:evs=sorted([e for d in (-1,1) for e in generate(rows,d)[1]], key=lambda e:(e['j'],e['dir']))
    calendar=co.defaultdict(list)
    for e in evs:
        e['triggers']=choices(rows,e)
        e['book']={r:fill(rows,e,e['triggers'].get(r),delay) for r in rules}
        for r,q in e['book'].items():
            if q['why']=='filled':calendar[q['entryIndex']].append((r,e,q))
    until={}
    for i in sorted(calendar):
        first={}
        for r,e,q in calendar[i]:
            if r in first:
                stats['same_open']+=1
                if first[r]==e['j']:stats['same_open_and_c1']+=1
            else:first[r]=e['j']
            if i<=until.get(r,-1):
                stats['same_exit_bar']+=i==until[r]
                e['book'][r]={'why':'busy'}
            else:until[r]=q['endIndex']
    return evs

def compare(root,js,block_filter,delay=0):
    code=r"""
const fs=require('node:fs'),path=require('node:path'),[file,root,filter,delay]=process.argv.slice(1)
const {simulate,rules,net,three,lock,order}=require(file),events={}
const aux=filter==='validation'
for(const coin of aux?['BNB','ADA','DOGE','LTC']:['BTC','ETH','SOL','XRP','LINK'])for(const tf of aux?['15m']:['1m','3m','15m','1h'])for(const q of aux?['validation']:['older','recent']){
 if(filter==='partial'&&q==='older'&&(tf!=='15m'||!['BTC','LINK','XRP'].includes(coin)))continue
 if(!['partial','all'].includes(filter)&&q!==filter)continue
 const raw=JSON.parse(fs.readFileSync(path.join(root,(q==='older'?'older':'')+coin+(tf==='3m'?'1m':tf)+'.json'),'utf8'))
 const data=tf==='3m'?three(raw):raw, cases=simulate(data,coin,tf,q)
 if(delay==='1'){
   for(const e of cases)for(const k of rules)e.orders[k]=order(data,e,e.s[k],1)
   lock(cases)
 }
 events[[coin,tf,q]]=cases.map(e=>{
   for(let order of Object.values(e.orders))if(order.why==='filled')order.fees=[0,3,6,10].flatMap(v=>[net(order,v),net(order,v,true)])
   return [e.j,e.direction,e.s,e.orders]
 })
}
console.log(JSON.stringify({rules,events}))
"""
    jsdata=json.loads(subprocess.run(['node','-e',code,str(js.resolve()),str(root),block_filter,str(delay)],text=True,capture_output=True,check=True).stdout)
    rules=jsdata['rules']
    stats=co.Counter()
    for group,data in jsdata['events'].items():
        coin,tf,block=group.split(',')
        raw='1m' if tf=='3m' else tf
        rows=read(root,('older' if block=='older' else '')+coin+raw,raw)
        evs=run(resample(rows) if tf=='3m' else rows,rules,stats,delay)
        expect(len(evs)==len(data),group,'events')
        for e,(j,d,s,book) in zip(evs,data):
            stats['events']+=1
            expect((e['j'],e['dir'],e['triggers'])==(j,d,s),group,j,'signals',e['triggers'],s)
            for r,q in e['book'].items():
                addr=(group,j,r)
                ref=book[r]
                expect(q['why']==ref['why'],addr,'status')
                stats['orders']+=1
                stats['why_'+q['why']]+=1
                if q['why']=='filled':
                    for k,v in q.items():
                        expect(ref[k]==v if isinstance(v,str) else math.isclose(v,ref[k],abs_tol=1e-8),addr,k,ref[k],v)
                    stats['exit_'+q['kind']]+=1
                    a=q['entry']
                    for idx,cost in enumerate([0,3,6,10]):
                        for z,suffix in enumerate(('price','best')):
                            b=q[suffix]
                            gross=d*(b-a)
                            charge=(a+b)*cost/10000
                            net=10000*(gross-charge)/a
                            expect(math.isclose(net,ref['fees'][2*idx+z],abs_tol=1e-8),addr,'cost',cost)
                            stats['fee_checks']+=1
    print('Signals and orders match. Extra delay:',delay)
    for key in sorted(stats): print(key,stats[key])
    if 'same_open_and_c1' not in stats:print('same_open_and_c1',0)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('input',type=Path)
    ap.add_argument('sim',type=Path)
    ap.add_argument('--partial',action='store_true')
    ap.add_argument('--block',default='all',choices=('all','validation',*BLOCKS))
    args=ap.parse_args()
    for delay in (0,1):compare(args.input,args.sim,'partial' if args.partial else args.block,delay)
