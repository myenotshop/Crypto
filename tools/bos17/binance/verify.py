"""Independent checks of Binance source bars and derived event summaries against the saved pilot."""
import argparse
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ASSETS=('BTC','ETH','SOL','XRP','LINK')

def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def save(path,header,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def aggregate(root,asset,tf,step):
    bars=[]
    for prefix in ('older',''):
        b=json.loads((root/(prefix+asset+tf+'.json')).read_text(),parse_float=Decimal)
        assert set(b)==set('tohlcv') and all(len(a)==8000 for a in b.values())
        bars.extend(zip(*(b[k] for k in 'tohlcv')))
    assert all(bars[i][0]-bars[i-1][0]==step for i in range(1,len(bars)))
    return bars

def cross(root):
    for asset in ASSETS:
        bars={tf:aggregate(root,asset,tf,s) for tf,s in (('1m',60),('15m',900),('1h',3600))}
        for lo,hi,ratio,step in [('1m','15m',15,900),('15m','1h',4,3600)]:
            src=bars[lo]
            actual={t:(o,h,l,c,v) for t,o,h,l,c,v in bars[hi]}
            mismatch=[0]*5
            count=0
            for i in range(len(src)-ratio+1):
                t=src[i][0]
                if t%step: continue
                part=src[i:i+ratio]
                merged=(part[0][1],max(b[2] for b in part),min(b[3] for b in part),
                        part[-1][4],sum(b[5] for b in part))
                for k,(observed,expected) in enumerate(zip(merged,actual[t])):
                    mismatch[k]+=int(observed!=expected)
                count+=1
            assert count==16000//ratio
            yield [asset,lo,hi,count,*mismatch]

def compare(old,new,out):
    keys={'results':['scope','interval','signal'],'by_coin':['coin','period','interval','signal'],
          'exclude_one':['drop','signal']}
    report=[]
    for filename,names in keys.items():
        def records(folder):
            items=read(folder/(filename+'.csv'))
            keyed={tuple(r[k] for k in names):r for r in items}
            if len(items)!=len(keyed):
                raise ValueError('duplicate results')
            return keyed
        a=records(old)
        b=records(new)
        if a.keys()!=b.keys():
            raise ValueError('different source groups')
        diff=[]
        for key in a:
            if a[key].keys()!=b[key].keys():
                raise ValueError('column mismatch')
            for k,v in a[key].items():
                if k not in names and v!=b[key][k]:
                    diff.append([*key,k,v,b[key][k]])
        save(out/(filename+'_differences.csv'),[*names,'field','old','binance'],diff)
        report.append([filename,len(a),sum(a[k]!=b[k] for k in a),len(diff)])
    save(out/'comparisons.csv',['table','rows','changed_rows','changed_fields'],report)
    print('Differences',report)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('data',type=Path)
    ap.add_argument('old',type=Path,help='round2/out18 with sources.csv, by_coin.csv, results.csv and exclude_one.csv')
    ap.add_argument('round2',type=Path,help='directory containing report.cjs, sim.cjs')
    a=ap.parse_args()
    d=a.data.resolve()
    old=read(a.old/'sources.csv')
    if len(old)!=18 or len(read(d/'manifest.csv'))!=30:
        raise ValueError('expected 18 old and 30 new blocks')
    for rec in read(d/'manifest.csv'):
        if hashlib.sha256((d/rec['source']).read_bytes()).hexdigest()!=rec['sha256_raw_json']:
            raise ValueError('changed source')
    rows=list(cross(d))
    print('Cross-resolution mismatches',sum(sum(r[4:]) for r in rows))
    save(d/'cross.csv',['asset','smaller','larger','compared','open','high','low','close','volume'],rows)
    sub=d/'subset18'
    sub.mkdir(exist_ok=True)
    for rec in old:
        file=Path(rec['source']).name
        shutil.copyfile(d/file,sub/file)
    if sorted(p.name for p in sub.glob('*.json'))!=sorted(r['source'] for r in old):
        raise ValueError('subset contamination')
    for src,dest,opts in [(sub,d/'out18',['--partial']),(d,d/'out30',['--partial'])]:
        subprocess.run(['node',str(a.round2/'report.cjs'),str(src),str(dest),*opts],check=True)
        loaded=read(dest/'sources.csv')
        expected=old if src==sub else read(d/'manifest.csv')
        assert {r['source'] for r in loaded}=={r['source'] for r in expected}
        primary=sum(int(r['eligible']) for r in read(dest/'results.csv')
                    if r['scope']=='main' and r['signal']=='close2')
        if primary!=(1252 if src==sub else 2114):
            raise ValueError('pilot count changed '+str(primary))
        if src==sub:
            compare(a.old,dest,d)
    if any(any(r[4:]) for r in rows):
        raise ValueError('cross-resolution differences, review cross.csv')

if __name__=='__main__':
    main()
