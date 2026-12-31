"""Diagnostic practice ONLY. Known lines, no chart inference, no Enot or editor.
The key never enters the visible dict. Arguments are integers in synthetic ticks.
"""
from collections import Counter,defaultdict
import json,random

def generate(seed=301226):
    rng=random.Random(seed)
    cases=[]
    for direction in (1,-1):
        for n in (9,12,19,24,27,36):
            for variant in range(4):
                middle=rng.randrange(1600,8600)
                scale=rng.randrange(1,7)
                # Closed bars prior to any contact, both structural lines already known.
                prices=[0]
                for k in range(1,n-2):
                    choices=[v for v in range(-11,12) if v!=prices[-1]]
                    prices.append(rng.choice(choices))
                prefix=[]
                def bar(a,b,high,low):
                    return tuple(middle+scale*i for i in (a,high,low,b))
                for a,b in zip(prices,prices[1:]):
                    prefix.append(bar(a,b,max(a,b)+rng.randrange(1,4),min(a,b)-rng.randrange(1,4)))
                for side in (1,-1):
                    # In each pair only the first tail close (and next open) changes.
                    # The wait twin has just a wick beyond on that first candle.
                    first=34+rng.randrange(0,6)
                    inside=17+rng.randrange(0,3)
                    second=43+rng.randrange(0,4)
                    third=second+(4 if variant%2==0 else -3)
                    for crosses in (True,False):
                        a=prices[-1]
                        tail=[]
                        for b,far,near in [(first if crosses else inside,first+2,side*a-2),
                                           (second,second+3,inside-2),
                                           (third,max(second,third)+2,min(second,third)-2)]:
                            b*=side
                            high,low=sorted((side*far,side*near),reverse=True)
                            tail.append(bar(a,b,high,low))
                            a=b
                        # Both twins have identical total length, wicks, last close, colour sequence and context.
                        data=dict(direction=direction,upper=middle+scale*24,lower=middle-scale*24,
                                  bars=tuple(prefix+tail))
                        event=('CONF' if direction==side else 'BOS') if crosses else 'WAIT'
                        cases.append((data,event))
    rng.shuffle(cases)
    return cases

def visible(data,k):
    if type(k)!=int or not 1<=k<=len(data['bars']):raise ValueError('invalid cutoff')
    return {name:data[name] for name in ('direction','upper','lower')}|dict(bars=data['bars'][:k])

def witness(data):
    # Only an oracle for this restricted construction. All positive cases have three consecutive
    # completed bodies and closes on one side. Do not apply to recrosses, dojis, or pause cases.
    bars=data['bars']
    if len(bars)>=3:
        for side in (1,-1):
            boundary=data['upper' if side==1 else 'lower']
            if all(side*(c-boundary)>0 for _,_,_,c in bars[-3:]):
                return 'CONF' if side==data['direction'] else 'BOS'
    return 'WAIT'

def report(cases):
    groups=defaultdict(Counter)
    lengths=defaultdict(Counter)
    single=Counter()
    count=0
    for data,key in cases:
        b=data['bars']
        for i,(o,h,l,c) in enumerate(b):
            if not (0<l<min(o,c)<=max(o,c)<h) or (i and o!=b[i-1][3]):raise ValueError('OHLC')
            sample=visible(data,i+1)
            if witness(sample)!=(key if i+1==len(b) else 'WAIT'):raise ValueError('label or timing')
            count+=1
        # Group by every feature except two fields: third-last close and second-last open.
        twin=(data['direction'],data['upper'],data['lower'],b[:-3],b[-3][:-1],b[-2][1:],b[-1])
        groups[twin][key]+=1
        lengths[len(b)][key]+=1
        single[key]+=1
    for labels in groups.values():
        if sum(labels.values())!=2 or labels['WAIT']!=1:raise ValueError('missing contrast')
    if not single or any(c['WAIT']!=2*c['CONF'] or c['CONF']!=c['BOS'] for c in lengths.values()):
        raise ValueError('length bias')
    return dict(sets=len(cases),contrasts=len(groups),prefix_checks=count,counts=dict(single),
                best_with_length=sum(max(c.values()) for c in lengths.values()),
                best_without_two_fields=sum(max(c.values()) for c in groups.values()),
                always_wait=single['WAIT'],exam=False,student_ran=False)
if __name__=='__main__':print(json.dumps(report(generate()),indent=2,sort_keys=True))
