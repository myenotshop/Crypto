"""Fixed synthetic comparison. Usage: python -B common07.py OWN_HYP01 ACK_DRIFT07
The two arguments must point to the pinned, reviewed directories.
No market, network, optimization or feedback of ground truth beyond arrival.
"""
import sys
import json
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import median
from dataclasses import dataclass

DAY=86_400_000
HORIZON=900_000
SEEDS=range(23000,23080)
CONFIGS=[(x,'time') for x in ('stable','noise','flip','loss','soften','fade','recovery','pause_flip')]
CONFIGS += [(x,d) for x in ('stable','flip','loss') for d in ('late','random','hidden')]
CHANGE=dict(flip=80,loss=80,soften=80,fade=60,recovery=60,pause_flip=80)
N=160
MODELS=('V2','V3','DRIFT07')

@dataclass(frozen=True)
class Episode:
    id:str
    ctx:str
    j:int
    at:int
    due:int
    got:int|None
    y:int

def chance(scene, ctx, j):
    if ctx=='B': return .15
    if ctx=='C': return .85 if j<80 else .50
    if ctx=='D': return .50
    if scene=='noise': return .50
    if scene in ('flip','pause_flip') and j>=80: return .10
    if scene=='loss' and j>=80: return .50
    if scene=='soften' and j>=80: return .65
    if scene=='fade': return .9-.4*min(max(j-60,0),60)/60
    if scene=='recovery' and 60<=j<110: return .50
    return .90

def series(scene,delivery,seed):
    rows=[]
    # Context-local independent random streams; identical truth across delivery.
    for c,ctx in enumerate('ABCD'):
        truth=Random(f'common07/{seed}/{ctx}')
        post=Random(f'common07/post/{seed}/{ctx}/{delivery}')
        for j in range(N):
            at=(4*j+c)*DAY//2+(60*DAY if scene=='pause_flip' and j>=80 else 0)
            due=at+HORIZON
            y=int(truth.random()<chance(scene,ctx,j))
            u=post.random()
            got=due
            if delivery=='late' and ctx=='A': got+=int(u*12*DAY)
            if delivery=='random' and u<.10: got=None
            if delivery=='hidden' and ctx=='A' and y==0 and u<.45: got=None
            rows.append(Episode(f'{ctx}{j}',ctx,j,at,due,got,y))
    return sorted(rows,key=lambda r:r.at)

class Prefix:
    """Direct equivalent of AwareBrain's strict eligible chronological prefix.
    Decisions are nonoverlapping within the input contexts; no I/O here.
    """
    def __init__(self,factory):
        self.state=factory()
        self.cards=[]
        self.known={}
        self.pos=0
    def arrive(self,ep,t,y):
        self.known[ep.j]=(t,y)
    def judge(self,ep):
        while self.pos<len(self.cards):
            e,issued=self.cards[self.pos]
            item=self.known.get(e.j)
            if item is None or item[0]>=ep.at: break
            self.state.resolve(e.at,item[1],issued)
            self.pos+=1
        report=self.state.forecast('awaiting' if self.pos<len(self.cards) else None)
        self.cards.append((ep,report))
        ans={'continue':1,'no_continuation':0,'unknown':None}[report['answer']]
        alarm=report['alarm']
        return dict(answer=ans,p=report['corrected_p'],
                    shadow=report['raw_p'],eval=report.get('evaluation_p',report['corrected_p']),
                    alarm=alarm['at'] if alarm else None,
                    warning=report['warning'] or report['excessive'],
                    veto=report['reason']=='skill_hold',reason=report['reason'])

def run(rows, factories, drift_factory):
    own={m:{c:Prefix(f) for c in 'ABCD'} for m,f in factories.items()}
    drift=drift_factory()
    out={m:{} for m in (*factories,'DRIFT07')}
    ev=[(e.at,1,e) for e in rows]+[(e.got,0,e) for e in rows if e.got is not None]
    byid={e.id:e for e in rows}
    try:
        for t,op,e in sorted(ev,key=lambda x:(x[0],x[1],x[2].id)):
            if not op:
                for ctxs in own.values(): ctxs[e.ctx].arrive(e,t,e.y)
                drift.observe(e.id,t,e.y)
                continue
            for m,ctxs in own.items(): out[m][e.id]=ctxs[e.ctx].judge(e)
            d=drift.decide(e.id,e.ctx,e.at,e.due)
            p=None if d['guess'] is None else (d['confidence']/1000 if d['guess']==1 else 1-d['confidence']/1000)
            out['DRIFT07'][e.id]=dict(answer=d['answer'],p=p,shadow=p,eval=p,
                                      alarm=byid[d['segment']].at if d['segment'] else None,
                                      warning=False,veto=False,reason=d['why'])
    finally: drift.close()
    for m in out:
        if set(out[m])!=set(byid): raise ValueError('incomplete cards')
    return out

def add_pair(bins,conf,ok):
    k=min(int(conf*20),19)
    b=bins[str(k)]
    b[0]+=1;b[1]+=conf;b[2]+=ok

class Aggregate:
    def __init__(self):
        self.total=self.right=self.wrong=self.held=self.missing_p=0
        self.brier=self.eval_brier=self.shadow_brier=0.0
        self.warning=self.veto=0
        self.bins=defaultdict(lambda:[0,0.,0])
        self.delivered_bins=defaultdict(lambda:[0,0.,0])
        self.reason=defaultdict(int)
        self.delays=[];self.withdraw=[];self.back=[]
        self.alarm_paths=self.false_paths=self.paths=0
    def row(self,e,r):
        self.total+=1
        p=r['p']; shadow=r['shadow']; ev=r['eval']
        self.missing_p+=p is None
        self.brier+=((.5 if p is None else p)-e.y)**2
        self.eval_brier+=((.5 if ev is None else ev)-e.y)**2
        self.shadow_brier+=((.5 if shadow is None else shadow)-e.y)**2
        self.warning+=r['warning'];self.veto+=r['veto']
        self.reason[r['reason']]+=1
        ans=r['answer']
        if ans is None: self.held+=1
        else:
            hit=int(ans==e.y)
            self.right+=hit;self.wrong+=1-hit
            if p is None: raise ValueError('answer without p')
            conf=p if ans==1 else 1-p
            add_pair(self.bins,conf,hit)
            if e.got is not None: add_pair(self.delivered_bins,conf,hit)
    def path(self,seq,card,start,end,change,scene,ctx):
        self.paths+=1
        scored=seq[start:end]
        for e in scored: self.row(e,card[e.id])
        alarms={card[e.id]['alarm'] for e in scored if card[e.id]['alarm'] is not None}
        # Count only newly visible alarms whose trigger belongs to the evaluated window.
        prev=card[seq[start-1].id]['alarm'] if start else None
        alarms.discard(prev)
        self.alarm_paths+=bool(alarms)
        boundary=seq[change].at if change is not None else None
        self.false_paths+=any(boundary is None or t<boundary for t in alarms)
        if change is not None and end==len(seq):
            stop=N if scene=='fade' and ctx=='A' else min(N,change+30)
            self.delays.append(next((e.j-change for e in seq[change:stop]
                    if (a:=card[e.id]['alarm']) is not None and a>=boundary),None))
            old=1
            self.withdraw.append(next((e.j-change for e in seq[change:stop] if card[e.id]['answer']!=old),None))
        if scene=='recovery' and ctx=='A' and end==len(seq):
            self.back.append(next((e.j-110 for e in seq[110:] if card[e.id]['answer']==1 and e.y==1),None))
    def result(self):
        assert self.total==self.right+self.wrong+self.held
        def cal(bins):
            n=sum(b[0] for b in bins.values())
            if not n:return None
            c=sum(b[1] for b in bins.values())/n;h=sum(b[2] for b in bins.values())/n
            return dict(n=n,confidence=round(c,6),accuracy=round(h,6),gap=round(c-h,6),
                        ECE=round(sum(abs(b[1]-b[2]) for b in bins.values())/n,6),
                        bins={k:[v[0],round(v[1]/v[0],6),round(v[2]/v[0],6)] for k,v in sorted(bins.items())})
        def waits(xs):
            found=[x for x in xs if x is not None]
            return dict(n=len(xs),missed=len(xs)-len(found),median=median(found) if found else None)
        return dict(n=self.total,right=self.right,wrong=self.wrong,held=self.held,
                    coverage=round((self.right+self.wrong)/self.total,6),
                    utility={str(c):round((self.right-c*self.wrong)/self.total,6) for c in (1,3,6)},
                    calibration=cal(self.bins),delivered_calibration=cal(self.delivered_bins),
                    brier=round(self.brier/self.total,6),eval_brier=round(self.eval_brier/self.total,6),
                    shadow_brier=round(self.shadow_brier/self.total,6),missing_p=self.missing_p,
                    warning=self.warning,veto=self.veto,reason=dict(self.reason),
                    paths=self.paths,alarm_paths=self.alarm_paths,false_paths=self.false_paths,
                    detect=waits(self.delays),withdraw=waits(self.withdraw),back=waits(self.back))

def compare(scene,delivery,factories,drift_factory,seeds=SEEDS):
    ag=defaultdict(Aggregate); shared=defaultdict(lambda:[0,0,0,0])
    for seed in seeds:
        rows=series(scene,delivery,seed)
        cards=run(rows,factories,drift_factory)
        for ctx in 'ABCD':
            seq=[e for e in rows if e.ctx==ctx]
            change=CHANGE.get(scene) if ctx=='A' else (80 if ctx=='C' else None)
            start=change if change is not None else 80
            for m,card in cards.items():
                ag[ctx,m,'post'].path(seq,card,start,N,change,scene,ctx)
                if change is not None: ag[ctx,m,'first30'].path(seq,card,change,min(N,change+30),None,scene,ctx)
            for m1,m2 in (('V2','DRIFT07'),('V2','V3'),('V3','DRIFT07')):
                s=shared[ctx,m1,m2]
                for e in seq[start:]:
                    a,b=cards[m1][e.id]['answer'],cards[m2][e.id]['answer']
                    if a is not None and b is not None:
                        s[0]+=1;s[1]+=a==e.y;s[2]+=b==e.y;s[3]+=a!=b
    return dict(metrics={'/'.join(k):v.result() for k,v in sorted(ag.items())},
                intersection={'/'.join(k):v for k,v in sorted(shared.items())})

def load(own,ack):
    sys.path[:0]=[str(Path(own).resolve()),str(Path(ack).resolve())]
    from durable07 import Durable
    from skill07 import MatchedScore
    from drift07 import Monitor
    return {'V2':Durable,'V3':MatchedScore},Monitor

if __name__=='__main__':
    factories,drift=load(*sys.argv[1:3])
    print(json.dumps({'seeds':[SEEDS.start,SEEDS.stop-1],
        'scenarios':{f'{s}/{d}':compare(s,d,factories,drift) for s,d in CONFIGS}},
        indent=1,sort_keys=True))
