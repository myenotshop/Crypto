"""Verify one closed capture and export top 32, actual trades and closed M5 in receive order."""
import gzip,json,sys,hashlib
from pathlib import Path
from replay import events, inspect, Book, replay, trade, need, units


def extract(path):
    info=replay(path)
    snap,_,_,end,clocks,digest=inspect(path)
    need(info['top20_matches']>0,'no independent depth match')
    book=Book(snap)
    ready=None
    raw=[]
    bars=[]
    last_recv=0
    recv_lag=[]
    for kind,at,d in events(path):
        need(at>=last_recv,'local clock moved back')
        last_recv=at
        if kind=='snapshot':
            ready=at
        if kind=='depth' and book.apply(d) and ready:
            frame,lo,hi=book.frame(32)
            raw.append(['book',at,*frame,lo,hi])
            recv_lag.append(at-d['E'])
        if kind=='trade':
            row,src=trade(d)
            need(row[2]>0 and src=='nq','no eligible quantity')
            raw.append(['trade',at,*row])
            recv_lag.append(at-d['E'])
        if kind=='bar':
            msg=json.loads(d)
            k=msg['k']
            need(k['x'] is True and k['i']=='5m' and k['s']=='STRKUSDT' and k['T']+1==k['t']+300000,'M5')
            close=k['T']+1
            need(k['t']%300000==0 and close<=at,'M5 received before close')
            prices=[units(k[x],100000) for x in 'ohlc']
            bars.append((close,at,prices))
            raw.append(['bar',at,k['t'],*prices[1:]])
    seg=info['segment']
    first_book=next(x[2] for x in raw if x[0]=='book')
    seg['start']=max(seg['start'],first_book)
    audit=[]
    for close,at,prices in bars:
        tape=[x[3] for x in raw if x[0]=='trade' and close-300000<=x[2]<close]
        need(tape and tape[-1]==prices[-1],'M5 close mismatch')
        full=close-300000>=seg['start']
        if full:
            need(prices==[tape[0],max(tape),min(tape),tape[-1]],'OHLC differs')
        audit.append(dict(close=close,received=at,ohlc=prices,full_tape=full,prints=len(tape)))
    need(len(set(x[0] for x in bars))==len(bars),'duplicate closed bar')
    info.update(bars=audit,clocks=clocks,
                clock_bounds=[max(x['remote']-x['recv'] for x in clocks),
                              min(x['remote']-x['sent'] for x in clocks)],
                min_receive_minus_E=min(recv_lag),
                min_receive_minus_T=min(x[1]-x[2] for x in raw if x[0]!='bar'))
    return dict(symbol='STRKUSDT',price_scale=100000,quantity_scale=10,
                qty_source='nq',info=info,events=raw)


def dump(data,file):
    raw=(json.dumps(data,separators=(',',':'))+'\n').encode()
    file.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
    return hashlib.sha256(raw).hexdigest()


if __name__=='__main__':
    data=extract(Path(sys.argv[1]))
    data['info']['note']='Reported r is the recorder clock. No clock correction inferred from REST midpoint.'
    print(json.dumps(data['info']))
    print('uncompressed SHA-256',dump(data,Path(sys.argv[2])))
