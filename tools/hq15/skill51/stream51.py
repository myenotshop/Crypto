"""Hypothesis for a single first impulse followed by one pullback. Synthetic bars only."""
from pathlib import Path
import json, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from hq15.training.reference import enot
FIELDS='level level_bar pullback_bar pullback local_at inner_bars close1_at close3_at role1 role3'.split()
def unknown():return dict(trend='не определено',**dict.fromkeys(FIELDS))

class Reader:
    def __init__(self):
        self.bars=[]
        self.sign=None
        self.level_bar=None
        self.cross=None
        self.closes=[]
        self.anchor=None
        self.invalid=False
    def step(self,bar):
        if self.invalid:return unknown()
        i=len(self.bars)+1
        if type(bar)!=list or len(bar)!=4 or any(type(k)!=int for k in bar):
            self.invalid=True;return unknown()
        self.bars.append(dict(stream='SIM/M1',end=i,received=i,final=True,**dict(zip('ohlc',bar))))
        b,issues=enot.validate(self.bars,i,i)
        if issues:
            self.invalid=True;return unknown()
        pivots={field:[p for p in enot.scan(b,field,None,True)['groups'] if p['kind']=='pivot'] for field in 'hl'}
        # The first local turn of the same side is the reference. Until three
        # closes cross it and an opposite pivot exists the impulse is unconfirmed.
        if not self.sign:
            possible=[]
            for sign,k,m in [(1,'h','l'),(-1,'l','h')]:
                if not pivots[k]:continue
                ref=pivots[k][0]
                start=ref['start']
                if not any(p['start']>start for p in pivots[m]):continue
                if sum(sign*(r['c']-ref['price'])>0 for r in b[start:])>=3:possible.append((sign,start))
            if len(possible)!=1:return unknown()
            self.sign,self.origin=possible[0]
        s=self.sign
        k,m,role=('h','l','HL') if s==1 else ('l','h','LH')
        if not self.level_bar:
            extreme=max(b[self.origin:],key=lambda r:s*r[k])
            if not any(p['start']==extreme['end'] for p in pivots[k]):return unknown()
            self.level_bar=extreme['end']
            self.level=extreme[k]
        if not self.cross and s*(b[-1][k]-self.level)>0:self.cross=i
        stop=self.cross if self.cross else i+1
        turn=[p for p in pivots[m] if self.level_bar<p['start']<stop]
        if self.cross and i==self.cross and turn:
            self.anchor=min(turn,key=lambda r:s*r['price'])
        if self.cross and s*(b[-1]['c']-self.level)>0:
            self.closes.append(i)
        if not turn:return unknown()
        pt=self.anchor or min(turn,key=lambda r:s*r['price'])
        inner=sorted({p['start'] for group in pivots.values() for p in group
                 if self.level_bar<p['start']<stop and p['start']!=pt['start']})
        def at(n):return self.closes[n-1] if len(self.closes)>=n else None
        return dict(trend='вверх' if s==1 else 'вниз',level=self.level,level_bar=self.level_bar,
            pullback_bar=pt['start'],pullback=pt['price'],local_at=pt['confirmed'],inner_bars=inner,
            close1_at=at(1),close3_at=at(3),role1=role if at(1) else 'локальная',
            role3=role if at(3) else 'локальная')

if __name__=='__main__':
    learner=Reader()
    for line in sys.stdin:print(json.dumps(learner.step(json.loads(line))),flush=True)
