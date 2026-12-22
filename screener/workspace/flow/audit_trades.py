"""Match individual trades to candle boundaries and to aggregate ID ranges. No raw rows written."""
from collect import checked,BEGIN,END,DAY
from pathlib import Path
from decimal import Decimal as D
import sys,json
def audit(src,pair,rows):
    manifest={}
    def it(kind):
        data=checked(src/f'{pair}-{kind}-{DAY}.zip',manifest)
        next(data)
        return data
    def ordered():
        import heapq
        buf=[]
        for line in it('trades'):
            heapq.heappush(buf,(int(line[0]),line))
            if len(buf)>1024:yield heapq.heappop(buf)[1]
        while buf:yield heapq.heappop(buf)[1]
    raw=ordered()
    quotes=[]
    missing=0
    excess=[]
    curr=next(raw)
    values=[[D(0),D(0),D(0)] for _ in rows]
    def add(t):
        i,p,q,v,stamp,b=t
        k=(int(stamp)-BEGIN)//60000
        if not(0<=k<1440 and b in ('true','false')):raise ValueError(t)
        if D(p)*D(q)!=D(v):quotes.append(t)
        v=D(p)*D(q)
        x=values[k];x[0]+=D(q);x[1]+=D(v)
        if b=='false':x[2]+=D(v)
    gaps=[];cross=0;other=0;bad_qty=0;count=0
    for aid,price,size,first,last,ts,side in it('aggTrades'):
        while curr and int(curr[0])<int(first):
            add(curr);gaps.append(curr);curr=next(raw,None)
        q=D(0)
        for j in range(int(first),int(last)+1):
            if curr is None or int(curr[0])>j:
                missing+=1
                continue
            if int(curr[0])<j:raise ValueError(('duplicate or disorder',pair,j,curr))
            add(curr);count+=1;q+=D(curr[2])
            if curr[5]!=side or D(curr[1])!=D(price):other+=1
            if int(curr[4])//60000!=int(ts)//60000:cross+=1
            curr=next(raw,None)
        if q!=D(size):
            bad_qty+=1
            excess.append((ts,D(size)-q))
    while curr:
        add(curr);gaps.append(curr);curr=next(raw,None)
    differs=sum([D(r[11]),D(r[9]),D(r[10])]!=v for r,v in zip(rows,values))
    print('wrong raw quote',len(quotes),quotes[:1])
    print(pair,manifest,'within',count,'differs M1',differs,'not covered',len(gaps),'qty',sum(D(t[2]) for t in gaps),'quote',sum(D(t[3]) for t in gaps),'cross',cross,'different side or price',other,'size differs',bad_qty)
    print('missing ids',missing,'excess',sum(x[1] for x in excess),excess[:3],'gaps',gaps[:3])
    print('raw minus candles',sum(v[0]-D(x[11]) for x,v in zip(rows,values)),[(j,v[0]-D(x[11])) for j,(x,v) in enumerate(zip(rows,values)) if v[0]!=D(x[11])][:8])
if __name__=='__main__':
    day=json.loads(Path(sys.argv[2]).read_text())['markets']
    for pair in ['BTCUSDT','ETHUSDT']:
        audit(Path(sys.argv[1]),pair,day[pair]['rows'])
