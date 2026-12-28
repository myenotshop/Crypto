"""Fresh paired cost experiment, seed 130000..130999, no market.
The stopping decision uses only channel receipts by the current decision.
"""
import heapq,json,sys
from multiprocessing import Pool
from statistics import mean,stdev
from math import sqrt
import lab07r as L
from recover07 import Gate,Card,SIZE,WINDOWS,TICKS,GRACE,ASKS

SEEDS=range(130000,131000)
CELLS=[
    ('mild',800,'errors/dead'),('mild',800,'errors/biased'),('mild',800,'errors/clean'),
    ('mild',900,'errors/dead'),('mild',900,'errors/biased'),
    ('recover',800,'errors/dead'),('recover',800,'errors/biased'),('recover',800,'errors/clean'),
    ('recover',900,'errors/clean'),('false50',800,'full'),
]
MODES=('BASE','NEVER','STOP2')

class ExperimentGate(Gate):
    def __init__(self, *args, policy):
        super().__init__(*args)
        self.policy=policy
        self.responses={}
        self.stopped=False

    def observe(self,position,received,y,audit=False):
        out=super().observe(position,received,y,audit)
        if audit:
            self.responses.setdefault(self._place[position],received)
        return out

    def advance(self):
        step=len(self._cards)
        if step==TICKS: raise ValueError('gate is over')
        at=self._times[step][0]
        self._tick(at)
        good,known=self._count(at)
        state,window,asks=self.state,self._cards[-1].window if step else None,[]
        dead=[k-g>SIZE-self._need for g,k in zip(good,known)]
        if state=='waiting':
            window=next((w for w,g in enumerate(good) if g>=self._need),None)
            state='opened' if window is not None else 'refused' if all(dead) or step==TICKS-1 else 'waiting'
        if self.policy=='STOP2':
            missed=sum(t+20<at and (i not in self.responses or self.responses[i]>=at)
                       for i,t in self._asked.items())
            self.stopped=self.stopped or missed>=2
        while self._next<SIZE*WINDOWS and self._times[self._next][1]+GRACE<=at:
            i,self._next=self._next,self._next+1
            w=i//SIZE
            if (self.policy!='NEVER' and not self.stopped and state=='waiting' and not dead[w]
                and not (i in self._known and self._known[i][0]<at)
                and sum(j//SIZE==w for j in self._asked)<ASKS):
                self._asked[i]=at
                asks.append(self._times[i][0])
        card=Card(self._sha,step,at,state,window,good,known,len(self._asked))
        self._cards.append(card)
        return card,tuple(asks)

def gate_run(w,signal,policy):
    s=w.s
    g=ExperimentGate(signal,w.p0,1,L.T[s+1:s+1+TICKS],policy=policy)
    queue=[]
    for i in range(s+1,s+1+TICKS):
        while queue and queue[0][0]<=L.T[i][0]:
            t,at,y,back=heapq.heappop(queue);g.observe(at,t,y,back)
        card,asks=g.advance()
        for at in asks:
            got=w.answer(at//L.STEP)
            if got: heapq.heappush(queue,(card.at+got[0],at,got[1],True))
        if card.state!='waiting':break
        got=w.first(i)
        if got:heapq.heappush(queue,(got[0],L.T[i][0],got[1],False))
    return g

def one(job):
    scene,p0,delivery,seed=job
    w0=L.World(scene,p0,seed)
    cards,_=L.audit_run(w0,0,'first',L.N-1,True)
    if w0.s is None:return None
    w=L.World(scene,p0,seed,delivery,w0.s)
    sig=cards[w0.s][1]
    result={}
    for mode in MODES:
        g=gate_run(w,sig,mode)
        if mode=='BASE':
            # Verify candidate implementation without intervention matches pinned original.
            old=L.gate_run(w,sig)
            assert g.cards==old.cards
        c=g.cards[-1]
        opened=c.state=='opened'
        o=w.s+1+c.step
        said=[]; watch_asks=0
        if opened:
            watch,watch_asks=L.audit_run(w,o+1,'watch',w.s+L.AFTER)
            said=[i for i,x in watch if x['answer'] is not None]
        cost=L.price(w,said,c.asked+watch_asks)
        result[mode]=dict(opened=opened,early=opened and w.p(o)<=p0/1000-.15+1e-9,
                          gate_asks=c.asked,watch_asks=watch_asks,said=cost['said'],
                          right=cost['right'],utility=cost['utility'],stopped=g.stopped,
                          refused_good=cost['good_held'],good=cost['good_n'])
    # Request stopping only removes evidence; for truthful same feed, never opens earlier than BASE.
    assert not result['STOP2']['opened'] or result['BASE']['opened']
    assert not result['NEVER']['opened'] or result['BASE']['opened']
    return result

def agg(rows):
    out={}
    for m in MODES:
        rs=[x[m] for x in rows]
        d={k:sum(r[k] for r in rs) for k in ('opened','early','gate_asks','watch_asks','said','right','stopped','refused_good','good')}
        d['utility']=round(mean(r['utility'] for r in rs),6)
        d['loss_openings_vs_base']=sum(x['BASE']['opened'] and not x[m]['opened'] for x in rows)
        dif=[x[m]['utility']-x['BASE']['utility'] for x in rows]
        mu=mean(dif);h=1.96*stdev(dif)/sqrt(len(dif)) if len(dif)>1 else 0
        d['paired_delta_95']=[round(x,6) for x in (mu,mu-h,mu+h)]
        out[m]=d
    return out

if __name__=='__main__':
    out={}
    with Pool(4) as pool:
        for cell in CELLS:
            rs=[r for r in pool.map(one,[(*cell,s) for s in SEEDS],20) if r is not None]
            key='/'.join(map(str,cell));out[key]={'signals':len(rs),'n':len(SEEDS),'policies':agg(rs)}
            print(key,len(rs),[(m,out[key]['policies'][m]['opened'],out[key]['policies'][m]['gate_asks'],out[key]['policies'][m]['utility']) for m in MODES],file=sys.stderr,flush=True)
    print(json.dumps(dict(seeds=[min(SEEDS),max(SEEDS)],rows=out),sort_keys=True,indent=2))
