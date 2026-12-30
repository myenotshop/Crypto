"""Open diagnostic of historical evidence, NOT a transferable rule or learner.
Two candles close beyond, third body comes back, compared with wick then two bodies.
Same side, line, extrema and colours. The question is about first occurrence only.
"""
from collections import Counter, defaultdict
import random, json
from paired_l1 import generate,visible,witness

def build(seed=301226):
    cases=[]
    rng=random.Random(seed)
    for base,expected in generate(seed):
        bars=base['bars']
        # Derive geometry from the common context only, never from a target label.
        scale=(base['upper']-base['lower'])//48
        mid=(base['upper']+base['lower'])//2
        side=1 if bars[-1][3]>mid else -1
        opening=bars[-1][0]
        closing=mid+side*scale*10
        back=(opening,max(opening,closing)+2*scale,min(opening,closing)-2*scale,closing)
        for delay in (3,7,11):
            # Identical suffix for both twins. Its highs and lows stay between lines.
            suffix=[]
            p=closing
            for j in range(delay):
                q=mid+scale*side*((j*7+delay)%15-7)
                suffix.append((p,max(p,q)+scale,min(p,q)-scale,q))
                p=q
            cases.append((dict(base,bars=bars[:-1]+(back,)+tuple(suffix)),expected,
                          None if expected=='WAIT' else len(bars)))
    rng.shuffle(cases)
    return cases

def trace(data,closes=False):
    # Diagnostic ONLY for a single controlled contact with consecutive bodies.
    counts={1:0,-1:0}
    for i,(o,h,l,c) in enumerate(data['bars'],1):
        for side,line in ((1,data['upper']),(-1,data['lower'])):
            distance=side*(c-line)
            if not closes:distance=max(distance,side*(o-line))
            counts[side]=counts[side]+1 if distance>0 else 0
            if counts[side]==3:return ('CONF' if side==data['direction'] else 'BOS',i)
    return 'WAIT',None

def audit(cases):
    answers=Counter()
    steps=0
    good=Counter()
    delays=Counter()
    masked=defaultdict(Counter)
    for x,key,at in cases:
        b=x['bars']
        if any(not (0<l<min(o,c)<max(o,c)<h) or (j and b[j-1][3]!=o)
               for j,(o,h,l,c) in enumerate(b)):raise ValueError('OHLC')
        if trace(x)!=(key,at):raise ValueError('unexpected case')
        for j in range(1,len(b)+1):
            expected=(key,at) if at and j>=at else ('WAIT',None)
            if trace(visible(x,j))!=expected:raise ValueError('early or lost')
            steps+=1
        answers[key]+=1
        if at:delays[len(b)-at]+=1
        good['strict_three_closes']+=int(trace(x,True)==(key,at))
        good['last_three_closes']+=int(witness(x)==key)
        features=(x['upper'],x['lower'],x['direction'],b[-3:],
                  tuple((h,l,c>o) for o,h,l,c in b))
        masked[features][key]+=1
    if not cases or any(sum(g.values())!=2 or g['WAIT']!=1 for g in masked.values()):
        raise ValueError('broken pair')
    return dict(rows=len(cases),twin_pairs=len(masked),prefixes=steps,labels=dict(answers),
                events_by_suffix=dict(sorted(delays.items())),
                correct_by_shortcut=dict(good),
                best_by_extremes_colors_last_three=sum(max(g.values()) for g in masked.values()),
                exam=False,student_ran=False,approved=False)

if __name__=='__main__':print(json.dumps(audit(build()),indent=2,sort_keys=True))
