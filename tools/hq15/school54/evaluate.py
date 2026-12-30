import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from market import load,original
from joined import points
from daily import read_daily,scan
from collections import Counter

def review(data,offset,count):
    initial=Counter();result=Counter();local=0;examples=[];total=Counter()
    for i in range(offset,offset+count,30):
        seq=data[i:i+30]
        ts=[1672531200+k*86400 for k in range(i,i+30)]
        assert len(seq)==30
        initial[original(seq)]+=1
        observed=scan(seq,ts)
        ans=observed['first']
        total.update([x['status'] for x in observed['tracks']])
        result[ans['status']]+=1
        assert read_daily(seq,ts[:5]+ts[6:]+[ts[-1]+86400])['status']=='invalid_time'
        assert read_daily(seq,[ts[0]]+ts[:-1])['status']=='invalid_time'
        ref=[dict(end=j,received=j,**dict(zip('ohlc',r))) for j,r in enumerate(seq,1)]
        check=sorted([x['start'],side,x['price'],x['confirmed']] for side,f in [(1,'h'),(2,'l')]
               for x in points.AI.scan(ref,f,None,True)['groups'] if x['kind']=='pivot')
        # Equal adjacent prices are not a strict single pivot.
        assert ans['points']==check,(i,ans['points'],check)
        local+=len(check)
        for j in range(1,len(seq)+1):
            sub=scan(seq[:j],ts[:j])
            u=sub['first']
            def identity(x):return (x['known'],x['point'],x['role'],x['edge'],x['anchor'])
            assert sorted(map(identity,sub['hits']))==sorted(identity(x) for x in observed['hits'] if x['known']<=j)
            assert u['points']==[x for x in check if x[3]<=j]
            if u['status']=='practice_candidate':
                assert u['known']<=j and ans['status']==u['status']
                assert (u['edge'],u['known'],u['line'])==(ans['edge'],ans['known'],ans['line'])
        for hit in observed['hits']:examples.append(dict(start=ts[0],known=hit['known'],point=hit['point'],role=hit['role']))
    return dict(initial=initial,first_anchor=result,all_tracks=total,strict_local_pivots=local,examples=examples)
if __name__=='__main__':
    stats={}
    for name in ['BTC','ETH','SOL']:
        bars=load(Path(sys.argv[1]),name)
        stats[name]=dict(input_sha256=hashlib.sha256(json.dumps(bars).encode()).hexdigest(),practice=review(bars,0,720))
        if '--transfer' in sys.argv:stats[name]['transfer']=review(bars,731,360)
    print(json.dumps(stats,indent=2))
