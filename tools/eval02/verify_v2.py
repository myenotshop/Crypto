"""Verify v2 with direct products instead of sums of logs, and exact tail sums."""
import json, hashlib, math, sys
from pathlib import Path
import numpy as np
if not __debug__:
    raise RuntimeError('assertions required')
sys.path.insert(0,str(Path(__file__).resolve().parent))
import eval02 as old

def alternative(x,mask):
    a=x.copy()
    a[mask]-=100
    n=a.shape[1]
    stops=np.zeros(len(x),int)
    for i in range(60,n+1,60):
        seen=mask[:,:i].sum(1)
        stops[(stops==0)&((seen>i//20)|(a[:,:i].sum(1)<-4*i))]=i
    good=a.sum(1)-np.max(a,axis=1)>.1*(n-1)
    bad=np.full(len(x),True)
    for length in (6,12):
        def split(r):
            return r.reshape(len(x),-1,length).sum(2)/length
        up=1+.0075*(split(a)-.1)
        down=1-.0075*(split(x)+.1)
        worst=up.argmin(axis=1)
        up[np.arange(len(x)),worst]-=.0075*5/length
        assert up.min()>0 and down.min()>0
        good &= np.prod(up,axis=1)>80
        bad &= np.prod(down,axis=1)>80
    return np.where(stops,'stop',np.where(good,'win',np.where(bad,'reject','open'))),stops

def replay():
    for j,w in enumerate(old.WORLDS):
        for alt in [0,1]:
            tr,ts=[np.random.default_rng([617312,j,alt,z]) for z in [0,1]]
            names=('v1','same','more_train','more_test','primary')
            hashes={s:hashlib.sha256() for s in names}
            counts={s:np.zeros(6,int) for s in names}
            for _ in range(50):
                v,m=old.generate(tr,w,(100,20,360))
                v[m]-=100
                if alt:
                    v[:,16:,:]+=4
                ids={k:v[:,:,:k].mean(2).argmax(1) for k in (60,360)}
                base,lost=old.generate(ts,w,(100,2880))
                for s in names:
                    who=ids[360 if s in ('more_train','primary') else 60]
                    useful=(who>=16)&bool(alt)
                    n=2880 if s in ('primary','more_test') else 240
                    actual=base[:,:n]+4*useful[:,None]
                    gaps=lost[:,:n]
                    verdict,stop=(alternative(actual,gaps) if s!='v1' else old.decide(actual,gaps,False))
                    counts[s]+=[sum(useful),sum((verdict=='win')&~useful)]+[sum(verdict==t) for t in ['open','stop','win','reject']]
                    hashes[s].update(''.join(f'{p},{v},{t}\n' for p,v,t in zip(who,verdict,stop)).encode())
            for s in names:
                print(w[0],alt,s,hashes[s].hexdigest(),*counts[s])

def check():
    data=json.loads(Path('v2.json').read_bytes())
    assert hashlib.sha256(Path('v2.py').read_bytes()).hexdigest()==data['code']
    rows=data['rows']
    assert len(set((r['world'],r['arm'],r['alt']) for r in rows))==len(rows)==60
    tail=.05/60
    def cdf(n,k,p):
        logp,logq=math.log(p), math.log1p(-p)
        return math.fsum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*logp+(n-i)*logq) for i in range(k+1))
    errors=[]
    traces=Path('replay.txt').read_text().splitlines()
    assert len(traces)==60
    for r,line in zip(rows,traces):
        k,n,b=r['event'],r['n'],r['bound']
        fields='world alt arm trace_sha256 useful_picks wrong_wins open stop win reject'.split()
        assert [str(r[key]) for key in fields]==line.split()
        assert n==5000 and r['rate']==k/n
        assert r['open']+r['reject']+r['win']+r['stop']==n and sum(r['stops'].values())==r['stop']
        assert k==(r['win']-r['wrong_wins'] if r['alt'] else r['win'])
        if r['alt']: assert r['useful_picks']>=k
        if r['alt'] and k==0:
            assert b==0.
        elif not r['alt'] and k==n:
            assert b==1.
        else:
            errors.append(abs((cdf(n,n-k,1-b) if r['alt'] else cdf(n,k,b))-tail))
        assert r['passed']==(b>=.80 if r['alt'] else b<=.05)
    assert max(errors)<1e-10
    assert data['passed']==all(r['passed'] for r in rows if r['arm']=='primary')
    print('60 traces, 60 bounds, max tail discrepancy',max(errors))

if __name__=='__main__':
    {'replay':replay,'check':check}[sys.argv[1]]()
