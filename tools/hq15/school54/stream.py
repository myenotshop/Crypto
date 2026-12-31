"""Independent chronological replay. Each step receives the new candle alone."""
from collections import deque
from datetime import datetime,timezone
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from market import load
from continuity import day,guard

class Stream:
    def __init__(self):
        self.points=deque(maxlen=4)
        self.recent=deque(maxlen=3)
        self.live=[]
        self.buffer=[]
        self.index=0
        self.t=None
        self.seen=set()
        self.published=[]
    def step(self,stamp,bar):
        if self.t is not None and stamp!=self.t+86400:raise ValueError('timeline')
        self.t=stamp
        self.index+=1
        i=self.index
        self.recent.append((stamp,bar))
        if len(self.recent)<3:return
        (_,prev),(mid,b),(_,nxt)=self.recent
        emitted=[]
        for sign,k in [(1,1),(-1,2)]:
            if sign*b[k]>max(sign*prev[k],sign*nxt[k]):
                emitted.append((sign,i-1,b[k],mid,b[3]))
        self.points.extend(emitted)
        if emitted and len(self.points)==4:
            a,z,q,r=self.points
            s=q[0]
            if (a[1]<z[1]<q[1]<r[1] and [a[0],z[0],r[0]]==[s,-s,-s] and
                s*(q[2]-a[2])>0 and s*(r[2]-z[2])>0):
                # The four-pivot setup becomes known now. Its historical pullback
                # was buffered from the third pivot. Never send data back in time.
                episode=dict(origin=a[3],line=q[2],start=q[3],boundary=z[2],sign=s,
                      count=0,steps=[],outside=0,touched=0,edge=None,edge_t=None,dup=False)
                for t,row,last in self.buffer:
                    if t<=q[3]:continue
                    if s*(row[3]-q[2])>=0 or not self.advance(episode,t,row,last):
                        break
                else:self.live.append(episode)
        self.live=[e for e in self.live if self.advance(e,stamp,bar,b[3])]
        if emitted:self.buffer=[item for item in self.buffer if item[0]>=self.points[0][3]]
        self.buffer.append((stamp,bar,b[3]))
    def advance(self,e,t,row,prev):
        s=e['sign'];line=e['line']
        o,h,l,c=row
        if (o!=prev and min(o,prev)<=line<=max(o,prev)) or o==c or line in (o,c):return False
        if s*(c-e['boundary'])<0:e['touched']+=1
        px=l if s>0 else h
        if s*(c-line)>0:
            if len(e['steps'])<3 or e['dup'] or e['edge'] is None or s*(px-e['edge'])<=0:return False
            e['outside']+=1
            if e['outside']==3:
                tag=(e['start'],e['edge_t'],t,s)
                if tag not in self.seen:
                    self.seen.add(tag)
                    self.published.append(dict(start=day(e['origin']),anchor=day(e['start']),
                         edge=day(e['edge_t']),known=day(t),counter_count=3,
                         direction='UP' if s==1 else 'DOWN',other_side_closes=e['touched'],
                         status='prior_crossing_review' if e['touched'] else 'needs_label',score=None,trade=False))
                return False
            return True
        if e['outside']:return False
        if e['edge'] is None or s*(px-e['edge'])<0:
            e.update(edge=px,edge_t=t,dup=False)
        elif px==e['edge']:e['dup']=True
        if (h<=line if s==1 else l>=line) and s*(c-o)<0 and len(e['steps'])<3:
            if e['steps'] and s*(c-e['steps'][-1])>=0:return False
            e['steps'].append(c)
        return True

def replay(seq,dates,target):
    feed=Stream()
    for t,b in zip(dates,seq):
        feed.step(t,b)
        expected=[r for r in target if r['known']<=day(t)]
        assert sorted(feed.published,key=str)==sorted(expected,key=str),(day(t),feed.published[-1:],expected[-1:])
    return len(feed.published)
if __name__=='__main__':
    report=json.loads(Path(__file__).with_name('continuous.json').read_bytes())
    for sym in ('BTC','ETH','SOL'):
        d=load(Path(sys.argv[1]),sym)
        dates=[1672531200+i*86400 for i in range(len(d))]
        print(sym,len(dates),replay(d,dates,report[sym]['records']))
