"""Independent reconciliation of report.cjs outputs from raw local windows."""
import argparse, csv, math, statistics, hashlib
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from verify_bos17 import read, resample, expect, TF, BLOCKS, COINS
from verify_exec import run

BASE=list(COINS)
MORE=['BNB','ADA','DOGE','LTC']
RULES='close2 close2sum close2gap close3 close3sum body2 body2sum body3 body3sum body3gap pilotBody body3min2 whole2 whole2sum whole3 whole3sum big1 big15 big2 big1third big15third big2third majority delay retry'.split()

def load_sets(root,partial):
    subsets=defaultdict(list)
    for coin in BASE+MORE:
        for tf in (TF if coin in BASE else ['15m']):
            src='1m' if tf=='3m' else tf
            for block in (BLOCKS if coin in BASE else ['validation']):
                key=('older' if block=='older' else '')+coin+src
                if partial and (coin not in BASE or block=='older' and (coin not in ('BTC','LINK','XRP') or tf!='15m')):continue
                rows=read(root,key,src)
                expect(rows[-1][0]==1798675200-TF[src]*(8001 if block=='older' else 1),'time',key)
                if tf=='3m':rows=resample(rows)
                sample=run(rows,RULES,Counter())
                for e in sample:
                    e.update(coin=coin,tf=tf,block=block,original=e['book'])
                    subsets[('results',block,tf)].append(e)
                    if coin in BASE:
                        subsets[('results','main',tf)].append(e)
                        subsets[('by_coin',coin,tf,block)].append(e)
                        if tf=='15m':
                            for omit in BASE:
                                if coin!=omit:subsets[('exclude_one',omit)].append(e)
                    subsets[('by_coin',coin,tf,'combined')].append(e)
                run(rows,RULES,Counter(),delay=1,evs=sample)
    return subsets

def net(q,side,cost,best=False):
    if q['why']!='filled':return 0
    a,b=q['entry'],q['best' if best else 'price']
    return (side*(b-a)-(a+b)*cost/10000)/a*10000

def describe(es,key):
    orders=[(e['original'][key],e) for e in es]
    n=len(es)
    strata=Counter(q['why'].split('_')[0] for q,e in orders)
    live=[(q,e) for q,e in orders if q['why']=='filled']
    count=len(live)
    ends=Counter(q['kind'] for q,e in live)
    x=lambda cost,best=False:[net(q,e['dir'],cost,best) for q,e in live]
    pnl=x(6)
    dd=None
    if len({e['coin'] for e in es})==1:
        dd,running=0,0
        closes=defaultdict(float)
        for (q,e),value in zip(live,pnl):
            closes[e['ts']+(1+q['endIndex']-e['j'])*TF[e['tf']]]+=value
        for t in sorted(closes):
            running=min(0,running+closes[t])
            dd=max(dd,-running)
    return [n,n-strata['absent'],strata['past'],strata['gap'],strata['busy'],count,
            ends['goal']+ends['goalGap'],ends['stop']+ends['stopGap'],ends['ambiguous'],ends['time'],
            sum(y>0 for y in pnl),statistics.mean(x(0)) if count else None,statistics.mean(pnl) if count else None,
            statistics.median(pnl) if count else None,sum(pnl)/n,*[sum(x(k))/n for k in (3,10,12)],
            sum(x(6,True))/n,sum(net(e['book'][key],e['dir'],6) for e in es)/n,dd]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('reports',type=Path)
    parser.add_argument('--partial',action='store_true')
    args=parser.parse_args()
    with (args.reports/'sources.csv').open(encoding='utf8') as f:
        manifest=list(csv.DictReader(f))
    expect(len(manifest)==(18 if args.partial else 34),'source count')
    expect(len({r['source'] for r in manifest})==len(manifest),'duplicate source')
    for r in manifest:
        name=r['source']
        expect(Path(name).name==name and name.endswith('.json'),'filename')
        expect(hashlib.sha256((args.input/name).read_bytes()).hexdigest()==r['sha256_raw_json'],name,'hash')
    print('OK source hashes',len(manifest))
    sets=load_sets(args.input,args.partial)
    checked=set()
    for name,ncol in [('results',2),('by_coin',3),('exclude_one',1)]:
        with (args.reports/(name+'.csv')).open(encoding='utf8') as f:
            rdr=csv.reader(f)
            labels=next(rdr)[ncol+1:]
            count=0
            for row in rdr:
                address=(name,*row[:ncol])
                k=row[ncol]; raw=row[ncol+1:]
                expect(address in sets and k in RULES and (address,k) not in checked,address,k)
                actual=describe(sets[address],k)
                expect(len(raw)==len(actual),address,k,'number of columns')
                for field,ref,v in zip(labels,raw,actual):
                    expect(ref=='' if v is None else ref!='' and abs(float(ref)-v)<=0.00000501,address,k,field,ref,v)
                checked.add((address,k));count+=1
            print('OK',name,'rows',count,'numeric columns',len(labels))
    expect(len(checked)==len(sets)*len(RULES),'missing rows')
if __name__=='__main__':main()
