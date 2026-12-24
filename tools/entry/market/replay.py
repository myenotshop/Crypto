"""Offline only. Validate one STRK segment and export one bounded exchange-time window."""
import argparse, gzip, hashlib, json, re, sys
from decimal import Decimal
from pathlib import Path

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def units(x, scale):
    need(isinstance(x,str) and re.fullmatch(r'[0-9]{1,15}(\.[0-9]{1,12})?',x), 'bad decimal')
    v=Decimal(x)*scale
    need(v==int(v), 'off grid')
    return int(v)

def levels(rows,descending,full=False):
    result={}
    for p,q in rows:
        p=units(p,100000)
        q=units(q,10)
        need(p>0 and (q or not full) and p not in result,'bad level')
        result[p]=q
    if full:
        need(result and list(result)==sorted(result,reverse=descending),'snapshot order')
    return result

def events(f):
    prev=-1
    with gzip.open(f,'rt',encoding='utf8') as z:
        for line in z:
            kind,at,mono,v=json.loads(line)
            need(int(mono)>=prev,'monotonic clock')
            prev=int(mono)
            if kind in ('depth','trade','snapshot','check','top'):
                v=json.loads(v)
            yield kind,at,v

def inspect(f):
    h=hashlib.sha256()
    with f.open('rb') as src:
        for block in iter(lambda:src.read(1048576),b''):
            h.update(block)
    need(h.hexdigest()==Path(str(f)+'.sha256').read_text().split()[0],'SHA-256')
    head=base=end=None
    checks={}; clocks=[]; tops={}
    for kind,at,d in events(f):
        need(end is None,'trailing event')
        if kind=='meta':head=d
        if kind=='snapshot':
            need(not base,'duplicate snapshot')
            base=d
        if kind=='top':
            need(d['s']=='STRKUSDT' and d['e']=='depthUpdate','wrong top')
            tops[d['u']]=d
        if kind=='check':checks[d['lastUpdateId']]=d
        if kind=='clock':clocks.append(d)
        if kind=='end':end=d
    need(head and (head['price_scale'],head['quantity_scale'])==(100000,10) and head['symbol']=='STRKUSDT' and head['version']==1 and
         units(head['tick'],100000)==units(head['step'],10)==1,'contract')
    need(base and end and end['anchored'],'unsealed or missing bridge')
    return base,checks,tops,end,clocks,h.hexdigest()

class Book:
    def __init__(self,snap):
        self.b=levels(snap['bids'],True,True)
        self.a=levels(snap['asks'],False,True)
        self.lo=min(self.b);self.hi=max(self.a)
        self.anchor=snap['lastUpdateId'];self.prev=None;self.t=0
        need(max(self.b)<min(self.a),'crossed snapshot')
    def apply(self,d):
        need(d['s']=='STRKUSDT' and d['e']=='depthUpdate' and d['U']<=d['u'],'depth format')
        if self.prev is None:
            if d['u']<self.anchor:return False
            need(d['U']<=self.anchor,'missing bridge')
        else:
            need(d['pu']==self.prev and d['u']>self.prev,'broken chain')
        need(d['T']>=self.t,'depth time')
        for rows,side,desc in ((d['b'],self.b,True),(d['a'],self.a,False)):
            for p,q in levels(rows,desc).items():
                if p<self.lo or p>self.hi:continue
                if q:side[p]=q
                else:side.pop(p,None)
        need(self.b and self.a and max(self.b)<min(self.a),'empty or crossed book')
        self.prev=d['u'];self.t=d['T']
        return True
    def verify(self,snap):
        need(self.prev==snap['lastUpdateId'],'different update IDs')
        b=levels(snap['bids'],True,True);a=levels(snap['asks'],False,True)
        for left,right,ok in [(self.b,b,lambda p:p>=max(self.lo,min(b))),
                              (self.a,a,lambda p:p<=min(self.hi,max(a)))]:
            shared={p:q for p,q in left.items() if ok(p)}
            need(shared and shared=={p:q for p,q in right.items() if ok(p)},'REST mismatch')
    def frame(self,n):
        bp=sorted(self.b,reverse=True)[:n];ap=sorted(self.a)[:n]
        return ([self.t,[[p,self.b[p]] for p in bp],[[p,self.a[p]] for p in ap]],
                bp[-1] if len(self.b)>n else self.lo,ap[-1] if len(self.a)>n else self.hi)

def trade(d):
    need(d['e']=='aggTrade' and d['s']=='STRKUSDT' and type(d['m'])==bool,'trade format')
    q=units(d['q'],10);p=units(d['p'],100000)
    src='nq' if 'nq' in d else 'q'
    n=units(d[src],10)
    need(0<=n<=q and q>0 and p>0 and d['f']<=d['l'],'trade units')
    return [d['T'],p,n,'sell' if d['m'] else 'buy'],src

def replay(file,t0=None,duration=60000,n=100,max_age=1000):
    need(1<=n<=1000 and 1<=duration<=60000 and max_age>0,'window limits')
    snap,checks,tops,end,clocks,digest=inspect(file)
    book=Book(snap)
    agg=last=dt=tt=None
    first=first_trade=0
    confirmed=hits=count=cnt=excluded=0
    gaps=0
    frames=[];trades=[];sources=[];lag=[]
    until=t0+duration if t0 is not None else None
    for k,at,d in events(file):
        if k=='depth':
            if not book.apply(d):continue
            count+=1;first=first or d['T'];lag.append(at-d['E'])
            if d['u'] in tops:
                top=tops[d['u']]
                b=levels(top['b'],True,True);a=levels(top['a'],False,True)
                need(len(b)==len(a)==20 and sorted(book.b.items(),reverse=True)[:20]==list(b.items())
                     and sorted(book.a.items())[:20]==list(a.items()),'depth20 mismatch')
                confirmed+=1
            if d['u'] in checks:
                book.verify(checks[d['u']]);hits+=1
            if dt is not None:gaps=max(gaps,d['T']-dt)
            dt=d['T']
            if t0 is not None and dt<=until:
                if dt<=t0:frames.clear()
                elif frames and frames[-1][0][0]==dt:frames.pop()
                frames.append(book.frame(n))
        if k=='trade':
            row,src=trade(d)
            if agg is not None:
                need(d['a']==agg+1 and d['f']==last+1 and d['T']>=tt,'trade gap')
            agg,last,tt=d['a'],d['l'],d['T'];first_trade=first_trade or tt
            lag.append(at-d['E']);cnt+=1
            if t0 is not None and t0<=tt<=until:
                if row[2]:trades.append(row);sources.append(src)
                else:excluded+=1
    need(count==end['depths'] and cnt==end['trades'] and count and cnt,'counts')
    start=max(first,first_trade,snap['T']);stop=min(dt,tt)
    need(start<stop,'no common time')
    segment=dict(id=digest,start=start,end=stop,reason=end['reason'])
    if t0 is None:
        lag.sort()
        return dict(segment=segment,depth=count,trades=cnt,matching_checks=hits,check_attempts=len(checks),
                    top20_matches=confirmed,top20_samples=len(tops),max_depth_gap_ms=gaps,clock=min(clocks,key=lambda x:x['rtt'],default=None),
                    raw_receive_minus_E_p95_ms=lag[int(.95*(len(lag)-1))])
    need(start<=t0<until<=stop,'window outside one confirmed segment')
    times=[x[0][0] for x in frames]
    need(times and start<=times[0]<=t0 and until-times[-1]<=max_age and
         all(0<b-a<=max_age for a,b in zip(times,times[1:])),
         'unconfirmed or stale frame')
    return dict(symbol='STRKUSDT',price_scale=100000,quantity_scale=10,segment=segment,
                t0=t0,deadline=until,frames=[x[0] for x in frames],bid_edge=[x[1] for x in frames],
                ask_edge=[x[2] for x in frames],trades=trades,qty_source=sources,
                zero_nq_excluded=excluded,limit_has_nq=all(s=='nq' for s in sources))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path);p.add_argument('--t0',type=int)
    p.add_argument('--ms',type=int,default=60000);p.add_argument('--levels',type=int,default=100)
    p.add_argument('--max-age',type=int,default=1000);p.add_argument('--output',type=Path)
    args=p.parse_args()
    result=replay(args.file,args.t0,args.ms,args.levels,args.max_age)
    with (args.output.open('x') if args.output else sys.stdout) as out:
        json.dump(result,out,separators=(',',':'));out.write('\n')
