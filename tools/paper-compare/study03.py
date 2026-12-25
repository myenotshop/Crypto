"""Paired offline test of USD-M coverage, never submits orders or contacts a server."""
from collections import Counter, defaultdict
import argparse, json, math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'paper-vps'))
import paper
from basket_coverage import observe, schedule

def split(info,tickers,t):
    production,n=paper.basket(info,tickers,t)
    names={x['symbol'] for x in info['symbols'] if x['status']=='TRADING'
           and x['contractType']=='PERPETUAL' and x['quoteAsset']=='USDT'
           and x.get('underlyingType')=='COIN' and paper.valid(x['symbol'])}
    by={}
    for x in tickers:
        if x['symbol'] not in names or abs(x.get('closeTime',0)-t)>90000:
            continue
        lo,hi,q=map(float,(x['lowPrice'],x['highPrice'],x['quoteVolume']))
        if 0<lo<=hi<math.inf and 0<q<math.inf:
            by[x['symbol']]=(hi/lo-1,q,int(x['count']))
    order=sorted(by)
    via=lambda i:sorted(order,key=lambda s:-by[s][i])
    top,cash=via(0)[:12],via(1)[:6]
    leaders=list(dict.fromkeys(top+cash))
    rotation=rotate(order,t//paper.M*5%n)
    if n!=len(order) or production!=unique(leaders+rotation):
        raise ValueError('basket mismatch')
    return order,leaders,rotation,top,cash,via(2)

def unique(items):
    return list(dict.fromkeys(items))

def rotate(names,start):
    return (names[start:]+names[:start])[:5]

def alternate(top,cash,rot,activity):
    old=unique(top+cash+rot)
    base=unique(top[:6]+cash+rot)
    extra=[s for s in activity if s not in old][:6]
    output=unique(base+extra+old)[:len(old)]
    if len(output)!=len(old) or not set(rot+cash)<=set(output):
        raise ValueError('unmatched budget')
    return output

def profile(order,active):
    by={}
    for group in ('up','down','swing'):
        names=[s for s in order if s in active and active[s]['group']==group]
        by[group]=sorted(names,key=lambda s:(-active[s]['score'],s))
    return by

def paired(leaders,rot,held):
    old=unique(leaders+rot)
    if held and held not in old:
        old.insert(0,held)
    new=schedule(leaders,rot,held)
    if set(old)!=set(new) or len(old)!=len(new):
        raise ValueError('queue changed')
    yield 'complete',old,new
    for cap in range(5,len(old),5):
        yield 'limit_'+str(cap),old[:cap],new[:cap]
    for s in old:
        yield 'one_symbol',[a for a in old if a!=s],[a for a in new if a!=s]
    for j in range(len(old)):
        yield 'one_slot',old[:j]+old[j+1:],new[:j]+new[j+1:]

def sweep(names,leaders,active,hold=False):
    aggregate=defaultdict(Counter)
    # Deterministic nonleader as a stress case. Not a claim about an actual open position.
    held=next((s for s in names if s not in leaders),None) if hold else None
    busy=set(active)
    for i in range(len(names)):
        rot=rotate(names,i)
        leaders_set=set(leaders)
        fresh=set(rot)-leaders_set
        for kind,old,new in paired(leaders,rot,held):
            a=aggregate[kind]
            a['n']+=1
            a['new_requested']+=len(fresh)
            a['leader_requested']+=len(leaders)
            for label,queue in [('old',old),('new',new)]:
                got=set(queue)
                stats=observe(leaders,rot,got,held)
                a[label+'_leaders']+=stats['leaders'][0]
                a[label+'_rotation']+=stats['rotation_only'][0]
                a[label+'_moving']+=len(busy & got & (leaders_set|fresh))
                a[label+'_false_complete']+=int(bool(fresh) and stats['current_threshold'] and not got&fresh)
                a[label+'_quality_ok']+=int(stats['research_coverage_ok'])
                if held:
                    a[label+'_watch_present']+=int(held in got)
                    pool=got if label=='old' else set(stats['ranking_pool'])
                    a[label+'_watch_only_in_pool']+=int(held not in leaders_set|fresh and held in pool)
    return dict(aggregate)

def evaluate(root):
    read=lambda name:json.loads((root/name).read_text())
    t=read('cut.json')
    if t%paper.M:raise ValueError('minute')
    names,leaders,rot,top,cash,activity=split(read('exchangeInfo.json'),read('ticker.json'),t)
    base=unique(leaders+rot)
    alt=alternate(top,cash,rot,activity)
    missing=[]
    active={}
    for symbol in names:
        try:
            raw=read('raw/'+symbol+'.json')
            c,v=paper.series(raw[-95:],t)
            m=paper.motion(c,v)
        except (FileNotFoundError,ValueError,IndexError,TypeError):
            missing.append(symbol)
            continue
        if m:
            active[symbol]=dict(score=m['score'],group={1:'up',-1:'down',0:'swing'}[m['side']])
    result=dict(t=t,available=len(names)-len(missing),universe=len(names),missing=missing,
                base=base,rotation=rot,alt=alt,full_profile=profile(names,active))
    for key,symbols in [('base',base),('alt',alt)]:
        result[key+'_profile']=profile(symbols,active)
        result[key+'_missing']=sorted(set(symbols)&set(missing))
    result['no_hold']=sweep(names,leaders,active)
    result['with_hold']=sweep(names,leaders,active,True)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    print(json.dumps(evaluate(p.parse_args().folder),indent=2,ensure_ascii=False,allow_nan=False))
