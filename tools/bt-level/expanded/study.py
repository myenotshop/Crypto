"""BT-LEVEL-02. Offline reproduction on Binance monthly 1m+5m futures archives."""
import sys, csv, hashlib, json, calendar
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'review')]
import level as L
import run
import accept
from oracle import settle

PAIRS='BTCUSDT ETHUSDT SOLUSDT XRPUSDT LINKUSDT DOGEUSDT'.split()
def stamp(m,d=1):
    return int(datetime(2025,m,d,tzinfo=timezone.utc).timestamp()*1000)
START,END=stamp(2,17),stamp(5,31)
def hard(ok,msg):
    if not ok: raise ValueError(msg)
def read(src,symbol,step,manifest):
    period='1m' if step==60000 else '5m'
    data=[]
    for m in range(2,6):
        name=f'{symbol}-{period}-2025-{m:02}.zip'
        z=src/name
        digest,filename=(src/(name+'.CHECKSUM')).read_text().split()
        hard(filename.lstrip('*')==name and digest==hashlib.sha256(z.read_bytes()).hexdigest(),name)
        part,record=run.load(z,step)
        hard(len(part)==calendar.monthrange(2025,m)[1]*86400000//step and part[0].t==stamp(m)
             and part[-1].t+step==stamp(m+1),name)
        manifest.append(record)
        data.extend(part)
    L.check(data,step)
    return data

def examine(src,symbol,manifest):
    bars=read(src,symbol,L.M5,manifest)
    fine=read(src,symbol,L.M1,manifest)
    discrepancies=run.compare_m1(bars,fine)
    sig,outs=accept.audit(symbol,bars,fine,start=START,stop=END)
    raw=[(b.t,b.o,b.h,b.l,b.c,b.v) for b in bars]
    clocks={b.t+L.M5:i for i,b in enumerate(bars)}
    events={side:{s.k for s in L.scan(data).signals if s.independent}
            for side,data in [('long',bars),('short',L.mirror(bars))]}
    features=L.features(bars)
    chosen={}
    extra=[]
    for item in sig:
        if not item['independent']: continue
        sid=item['id']
        k=clocks[accept.millis(item['signal_t'])]
        if not item['control_t']:
            chosen[sid]=(k,None)
            continue
        j=clocks[accept.millis(item['control_t'])]
        chosen[sid]=(k,j)
        hard(j+84<k,sid)
        after=set(range(j+1,j+85))
        extra.append(dict(id=sid,side=item['side'],signal=item['signal_t'],control=item['control_t'],
             forward_same=int(bool(after&events[item['side']])),forward_any=int(bool(after&set.union(*events.values()))),
             range_greater=int(features[k][2]>features[j][2]),volume_greater=int(bars[k].v>bars[j].v),
             dist=item['control_distance']))
    smap={s['id']:s for s in sig}
    changed=0
    for r in outs:
        if r.get('flag'):
            s=smap[r['id']]
            k,j=chosen[r['id']]
            i=j if r['role']=='control' else k
            ratio=bars[i].c/bars[k].c
            plain=settle(raw,i,float(s['level'])*ratio,float(s['atr'])*ratio,
                    1 if s['side']=='long' else -1,r['entry'],'3%' if r['exit']=='3pct' else '2R')
            changed+=int(abs(plain[6]-float(r['pct']))>1e-7)
    stats=dict(pair=symbol,M5=len(bars),M1=len(fine),mismatch_ohlc=len(discrepancies),
        breaks=len(sig),independent=len(chosen),matched=len(extra),outcomes=len(outs),
        flags=dict(Counter(r['flag'] for r in outs if r.get('flag'))),M1_changes=changed)
    print(stats,flush=True)
    return sig,outs,extra,stats,[dict(symbol=symbol,t=t) for t in discrepancies]

def main(src,out):
    hard(__debug__,'Do not disable assertions')
    out.mkdir(parents=True,exist_ok=False)
    signals=[]; outcomes=[]; diag=[]; stats=[]; files=[]; diff=[]
    for pair in PAIRS:
        s,o,e,n,bad=examine(src,pair,files)
        signals.extend(s);outcomes.extend(o);diag.extend(e);stats.append(n);diff.extend(bad)
    hard(len(files)==48 and len(signals)>0,'coverage')
    run.save(out/'signals.csv',signals)
    run.save(out/'outcomes.csv',outcomes)
    run.save(out/'controls.csv',diag)
    run.save(out/'mismatches.csv',diff)
    run.save(out/'daily.csv',run.daily(outcomes))
    def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    meta=dict(source='https://data.binance.vision/data/futures/um/monthly/klines/{SYMBOL}/{INTERVAL}/{FILE}',
              start=run.iso(START),exclusive_end=run.iso(END),archives=files,pairs=stats,
              outputs={p.name:digest(p) for p in sorted(out.glob('*.csv'))})
    (out/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
