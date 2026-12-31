"""One independent append-only stream. Never passes IDs or keys into the learner."""
import sys
from pathlib import Path
if __package__:
    from ..training35 import local_points as old
else:
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
    from hq15.training35 import local_points as old


class Stream:
    def __init__(self, prices, rule):
        if tuple(rule) not in old.SPACE:
            raise ValueError('unsupported local rule')
        self.prices = tuple(prices)
        self.rule = tuple(rule)
        self.clock = 0
        self.received = []
        self.bars = {}
        self.next_center = 2
        self.points = []
        self.replay = False

    def advance(self, t, arrivals):
        """New packets only, exactly once. Empty batch advances the clock too."""
        if type(t) is not int or t != self.clock+1:
            raise ValueError('nonsequential replay clock')
        self.clock = t
        for source in arrivals:
            if type(source) is not dict or type(source.get('received')) is not int:
                continue  # same quarantine as AI02.cut
            b = source.copy()
            self.received.append(b)
            k = b.get('end')
            # On protocol anomalies let the original gate decide on this and all later steps.
            if (self.replay or b['received']!=t or set(b)!=old.AI.FIELDS or type(k)!=int or
                    not 1<=k<=t or b['stream']!='SIM/M1' or type(b['final']) is not bool):
                self.replay = True
                continue
            if not b['final']:
                continue
            if (k in self.bars or any(type(b[f]) is not int for f in 'ohlc') or
                    not 0<b['l']<=min(b['o'],b['c'])<=max(b['o'],b['c'])<=b['h']):
                self.replay = True
                continue
            self.bars[k] = b
        if self.replay:
            return old.read(dict(t=t,rows=self.received),self.prices,self.rule)
        if len(self.bars)!=t:
            return None
        while self.next_center < t:
            i=self.next_center
            a,b,c=self.bars[i-1],self.bars[i],self.bars[i+1]
            for side in 'hl':
                if old.accepts(side,(a[side],b[side],c[side]),self.rule):
                    price=old.structure.price([b[k] for k in 'ohlc'],side,self.prices)
                    self.points.append([i,side,price,max(a['received'],b['received'],c['received'])])
            self.next_center+=1
        return [p.copy() for p in self.points]
