from gather import load,save,fetch,P,stop,q,e,cf,time
def match(a):
    b=load('bookTicker.json')
    ref=max(x['time'] for x in b)
    book={x['symbol']:x for x in b}
    def spread(x):
        if not x or not 0<=ref-x['time']<=5000:return None
        bid,ask=float(x['bidPrice']),float(x['askPrice'])
        if not 0<bid<=ask:return None
        return 200*(ask-bid)/(ask+bid)
    result=[dict(c,spread=spread(book.get(c['symbol']))) for c in a['candidates']]
    allowed=[c for c in result if c['spread'] is not None and c['spread']<=.05]
    print('reference',ref,'delay ms',ref-a['cut'],'total',len(result),'stale',sum(c['spread'] is None for c in result),'pass',len(allowed),flush=True)
    for x in allowed:print(x['symbol'],x['regime'],*[round(x[k],4) for k in ('band','recent','spread','q15')],flush=True)
    return allowed
def sample(symbol):
    if stop.is_set():return
    try:
        z=fetch('depth?'+q.urlencode(dict(symbol=symbol,limit=100)))
        bids,asks=([[float(p),float(qty)] for p,qty in z[s]] for s in ['bids','asks'])
        b,a=bids[0][0],asks[0][0]
        if not 0<b<=a:raise ValueError('crossed')
        buy=sum(p*qty for p,qty in asks if p<=a*1.001)
        sell=sum(p*qty for p,qty in bids if p>=b*.999)
        return dict(symbol=symbol,at=z['T'],spread=200*(a-b)/(a+b),bid100=round(sell),ask100=round(buy))
    except Exception as x:
        if isinstance(x,e.HTTPError) and x.code in (403,418,429,451):stop.set()
        print(symbol,str(x)[:80],flush=True)
if __name__=='__main__':
    a=match(load('replay.json'))
    symbols=[x['symbol'] for x in a]
    out=[]
    for i in range(3):
        if stop.is_set() or not symbols:break
        with cf.ThreadPoolExecutor(5) as pool:
            out.append(list(pool.map(sample,symbols)))
            save('samples.json',out)
        if i<2:time.sleep(5)
