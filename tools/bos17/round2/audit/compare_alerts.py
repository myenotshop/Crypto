"""C2 vs C3 on the same denominator. A research score only, no trade or other execution."""
import argparse,csv,sys
from collections import Counter
from itertools import product
from pathlib import Path
from verify_bos17 import COINS, TF, BLOCKS, read, resample, generate, expect

def paired(rows):
    t,o,h,l,c,_=map(list,zip(*rows))
    for side in (-1,1):
        _,es=generate(rows,side)
        for e in es:
            if 'two' not in e['hits'] or e['end']<=1:
                continue
            # Only decisions available at closing C2. Confirmed A remains fixed.
            j=e['j']
            atr=sum(max(h[k],c[k-1])-min(l[k],c[k-1]) for k in range(j-14,j))/14 if j>=15 else 0
            dist1=(e['A']-side*c[j])/atr if atr else None
            dist2=(e['A']-side*c[j+1])/atr if atr else None
            def bucket(x):
                return 'na' if x is None else 'near' if x<=1 else 'middle' if x<=2 else 'far'
            expect((dist1 is None) or (dist1>0 and dist2>0), j, 'boundary')
            kind='strong' if 'strong' in e['hits'] else 'rest' if j>=20 else 'cold'
            cls='wait' if e['end']==2 else 'hold' if 'three'in e['hits'] else 'filter'
            yield dict(C1=bucket(dist1),C2=bucket(dist2),kind=kind,cls=cls,outcome=e['term'])

def score(es):
    tab=Counter((e['cls'],e['outcome']) for e in es)
    take=lambda name:[tab[name,k] for k in ('target','cancel','both','open')]
    a,b,z=take('wait'),take('filter'),take('hold')
    t,c,u,v=[sum(s) for s in zip(a,b,z)]
    expect(t+c+u+v==len(es),'count')
    return [len(es),t,c,u,v,*a,*b,*z,t-c,z[0]-z[1],a[0]+b[0]-a[1]-b[1]]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('input',type=Path)
    ap.add_argument('--partial',action='store_true')
    ap.add_argument('--block',choices=BLOCKS)
    args=ap.parse_args()
    base=[]
    for coin,tf,block in product(COINS,TF,(args.block,) if args.block else BLOCKS):
        if args.partial and block=='older' and (coin not in ('BTC','LINK','XRP') or tf!='15m'):continue
        src='1m' if tf=='3m' else tf
        data=read(args.input,('older' if block=='older' else '')+coin+src,src)
        if tf=='3m':data=resample(data)
        for e in paired(data):
            e.update(coin=coin,tf=tf,block=block)
            base.append(e)
    groups={'all':base}
    for key,dims in [('coin',COINS),('tf',TF),('block',BLOCKS),('kind',['strong','rest','cold'])]:
        for value in dims:
            groups[value]=[e for e in base if e[key]==value]
    for key in ('C1','C2'):
        for b in ('near','middle','far','na'):
            groups[key+'_'+b]=[e for e in base if e[key]==b]
            for k in ['strong','rest']:
                groups[key+'_'+b+'_'+k]=[e for e in base if e[key]==b and e['kind']==k]
    writer=csv.writer(sys.stdout,lineterminator='\n')
    cols=['target','cancel','both','open']
    writer.writerow(['group','N',*[tag+'_'+c for tag in ('at_C2','while_waiting','filtered','at_C3') for c in cols],
                     'alert_score_C2','alert_score_C3','delta_C2_minus_C3'])
    for name,es in groups.items():
        if es:writer.writerow([name,*score(es)])
if __name__=='__main__':main()
