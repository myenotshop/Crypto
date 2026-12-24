"""Offline diagnostic for SCR-005. Does not change selection or the primary verdict."""
from collections import defaultdict
from math import sqrt,fsum
from statistics import fmean
import json
import hashlib
import sys
import loader
from path6h import MIN

BTC='BTCUSDT'


def closes(bars, end, n):
    items=[bars.rows.get(t) for t in range(end-(n+1)*MIN,end,MIN)]
    return [x[3] for x in items] if all(items) else None


def relationship(coin, btc):
    if not coin or not btc or len(coin)!=len(btc) or len(coin)<3:
        return None,None
    def centered(series):
        diff=[y/x-1 for x,y in zip(series,series[1:])]
        avg=fmean(diff)
        return [x-avg for x in diff]
    a,b=centered(coin),centered(btc)
    aa,bb=fsum(i*i for i in a),fsum(i*i for i in b)
    if not aa or not bb:
        return None,None
    ab=fsum(i*j for i,j in zip(a,b))
    return max(-1,min(1,ab/sqrt(aa*bb))),ab/bb


def before(asset, btc, t):
    # Last hour for observed strength. Fit beta strictly on the preceding six hours.
    a,b=closes(asset,t,60),closes(btc,t,60)
    corr,_=relationship(a,b)
    _,beta=relationship(closes(asset,t-60*MIN,360),closes(btc,t-60*MIN,360))
    window=dict(corr_60m=corr,beta_prior_360m=beta,coin_pct=None,btc_pct=None,excess_pp=None)
    if a and b:
        x,y=100*(a[-1]/a[0]-1),100*(b[-1]/b[0]-1)
        window.update(coin_pct=x,btc_pct=y,excess_pp=None if beta is None else x-beta*y)
    return window


def after(asset,btc,t,beta):
    # Compare simultaneous closes at a fixed horizon, never two separate extrema.
    a=t+MIN
    end=a+360*MIN
    if beta is None or not all(b.usable(a,end) for b in (asset,btc)):
        return None
    x,y=[100*(b.rows[end-MIN][3]/b.rows[a][0]-1) for b in (asset,btc)]
    return dict(coin_pct=x,btc_pct=y,excess_pp=x-beta*y)


def summarize(events, source):
    btc=source(BTC)
    todo=defaultdict(set)
    for e in events:
        if e['symbol']==BTC:
            continue
        for s in [e['symbol'],*e['controls']]:
            if s!=BTC:
                todo[s].add(e['T'])
    stats={}
    for s,times in todo.items():
        bars=source(s)
        for t in sorted(times):
            prev=before(bars,btc,t)
            stats[s,t]=dict(before=prev,after=after(bars,btc,t,prev['beta_prior_360m']))
    entries=[]
    buckets=defaultdict(list)
    for e in events:
        s,t=e['symbol'],e['T']
        if s==BTC:
            continue
        x=stats[s,t]
        comparisons=[stats[k,t]['after'] for k in e['controls'] if k!=BTC and stats[k,t]['after']]
        diff=None
        if x['after'] and comparisons:
            diff=x['after']['excess_pp']-fmean(y['excess_pp'] for y in comparisons)
            buckets[e['status'],t].append(diff)
        entries.append(dict(symbol=s,T=t,status=e['status'],**x,comparison_n=len(comparisons),
                            relative_to_controls_pp=diff))
    summary={}
    for group in ('active','narrow_range'):
        cells=[fmean(v) for (kind,t),v in buckets.items() if kind==group]
        rows=[x for x in entries if x['status']==group]
        summary[group]=dict(events=len(rows),known_beta=sum(x['before']['beta_prior_360m'] is not None for x in rows),
                            compared=sum(x['relative_to_controls_pp'] is not None for x in rows),
                            timestamps=len(cells),equal_time_diff_pp=fmean(cells) if cells else None)
    return dict(summary=summary,events=entries)


def offline(folder):
    def no_net(url):
        raise RuntimeError('offline only')
    ld=loader.Loader(folder,get=no_net)
    result=json.loads((ld.folder/'result.json').read_text(encoding='utf-8'))
    if result['params']!=ld.params or result['mismatches']!=0:
        raise ValueError('unverified result')
    for key in ('manifest','selection'):
        if hashlib.sha256((ld.folder/(key+'.json')).read_bytes()).hexdigest()!=result[key+'_sha256']:
            raise ValueError('changed source')
    names=set(ld.universe())
    manifest=json.loads((ld.folder/'manifest.json').read_text(encoding='utf-8'))
    def checked(s):
        if s not in names:
            raise ValueError('symbol outside original list')
        for _,label,_,_ in ld.files:
            file=ld.folder/f'{s}-1m-{label}.zip'
            if (hashlib.sha256(file.read_bytes()).hexdigest() if file.exists() else None)!=manifest[file.name]:
                raise ValueError('archive changed')
        return ld.bars(s)
    diagnostic=summarize(result['events'],checked)
    diagnostic.update(manifest_sha256=result['manifest_sha256'],params=ld.params)
    loader.save_json(ld.folder/'btc-context.json',diagnostic)
    return diagnostic['summary']


if __name__=='__main__':
    print(json.dumps(offline(sys.argv[1]),indent=2))
