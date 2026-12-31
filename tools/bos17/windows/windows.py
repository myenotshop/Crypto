#!/usr/bin/env python3
"""Offline, teacher-only candidate addresses. No prices or outcomes are exported."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import csv, hashlib, itertools, json, math, sys

COINS=('BTC','ETH','LINK','SOL','XRP')
TFS={'15m':900,'1h':3600}
END=1798675200 # 2026-12-31 00:00 UTC
N=8000
WIDTH=96
LABELS=('up','down','range','unclear')
def iso(t):
    return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
def check(condition,reason):
    if not condition: raise ValueError(reason)

def classify(h,l,c):
    """Last 24 closed bars, two blocks of 12, 23 changes within the slice."""
    check(len(h)==len(l)==len(c)==24,'classification width')
    delta=c[-1]-c[0]
    travel=math.fsum(abs(a-b) for a,b in zip(c,c[1:]))
    if not travel: return 'unclear'
    eff=abs(delta)/travel
    h1,h2=max(h[:12]),max(h[12:])
    l1,l2=min(l[:12]),min(l[12:])
    if eff>=0.42:
        if delta>0 and h2>h1 and l2>l1: return 'up'
        if delta<0 and h2<h1 and l2<l1: return 'down'
    span=max(h1,h2)-min(l1,l2)
    overlap=max(0,min(h1,h2)-max(l1,l2))
    if eff<=0.15 and span>0 and overlap>=0.60*span: return 'range'
    return 'unclear'

def scan(path,tf,older,digest):
    raw=path.read_bytes()
    check(hashlib.sha256(raw).hexdigest()==digest,'manifest '+path.name)
    bars=json.loads(raw)
    step=TFS[tf]
    start=END-(2 if older else 1)*N*step
    check(all(len(bars[k])==N for k in 'tohlcv'),'shape')
    history={f:[] for f in 'hlc'}
    result=[]
    for i,(t,o,h,l,c,v) in enumerate(zip(*(bars[k] for k in 'tohlcv')),1):
        check(t==start+(i-1)*step and t%step==0 and t+step<=END,'time')
        check(all(map(math.isfinite,(o,h,l,c,v))) and v>=0 and 0<l<=min(o,c)<=max(o,c)<=h,'ohlcv')
        for k in history: history[k].append(bars[k][i-1])
        if i%WIDTH: continue
        # Streaming path has consumed nothing later than the endpoint.
        label=classify(*(history[f][-24:] for f in 'hlc'))
        # Compare with batch slice. Re-reading a truncated 96-bar prefix
        # must give the same result even without the earlier history.
        window={f:bars[f][i-WIDTH:i] for f in 'hlc'}
        check(label==classify(*(window[f][-24:] for f in 'hlc')),'prefix mismatch')
        result.append((t+step,t+step-WIDTH*step,label))
    check(len(result)==N//WIDTH,'window count')
    return result

def select(items):
    # Nothing after the current close influences the selection.
    picked={}
    free=0
    for end,coin,tf,begin,label,block in items:
        key=(coin,tf,label)
        if begin<free or label=='unclear' or key in picked: continue
        picked[key]=(end,coin,tf,begin,label,block)
        free=end
    return list(picked.values())

def write(file,columns,rows):
    with file.open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(columns); w.writerows(rows)

def main(source,out):
    with (source/'manifest.csv').open(encoding='utf-8-sig',newline='') as f:
        hashes={r['source']:r['sha256_raw_json'] for r in csv.DictReader(f)}
    items=[]; stats=[]
    for tf,coin,older in itertools.product(TFS,COINS,(True,False)):
        name=('older' if older else '')+coin+tf+'.json'
        rows=scan(source/name,tf,older,hashes[name])
        block='older' if older else 'recent'
        cnt=Counter(r[2] for r in rows)
        stats.append([coin,tf,block,len(rows),*(cnt[k] for k in LABELS),hashes[name]])
        items.extend((e,coin,tf,b,k,block) for e,b,k in rows)
    items.sort()
    selected=select(items)
    # Truncate at every distinct scheduled close, including empty decisions.
    cuts=[i for i in range(1,len(items)+1) if i==len(items) or items[i][0]!=items[i-1][0]]
    for i in cuts:
        check(select(items[:i])==[r for r in selected if r[0]<=items[i-1][0]],'selection prefix')
    for a,b in itertools.combinations(selected,2):
        check(a[0]<=b[3] or b[0]<=a[3],'overlap')
    required=set(itertools.product(COINS,TFS,LABELS[:3]))
    missing=required-{(r[1],r[2],r[4]) for r in selected}
    print('windows',len(items),'prefix cutoffs',len(cuts),'selected',len(selected),'missing',sorted(missing))
    for tf in TFS:
        for coin in (*COINS,'ALL'):
            print(tf,coin,Counter(r[4] for r in items if r[2]==tf and (coin=='ALL' or r[1]==coin)))
    out.mkdir(parents=True,exist_ok=True)
    write(out/'counts.csv',['coin','tf','block','windows',*LABELS,'sha256_source'],stats)
    for fn,types in [('movement.csv',('up','down')),('range.csv',('range',))]:
        write(out/fn,['instrument','tf','block','candidate','start_utc','last24_start_utc','end_exclusive_utc','bars'],
              ([coin+'USDT',tf,b,k,iso(start),iso(end-24*TFS[tf]),iso(end),WIDTH]
               for end,coin,tf,start,k,b in selected if k in types))

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
