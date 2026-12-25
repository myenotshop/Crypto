"""enot-paper 1.0: no account, no orders. One atomic observation per closed minute."""
import concurrent.futures as futures
import json, math, os, re, shutil, sqlite3, sys, time
from pathlib import Path
import urllib.request as req
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

M = 60000
DB = 'paper.sqlite'
GIB = 1024**3
BASE = 'https://fapi.binance.com/fapi/v1/'
def now():
    return time.time_ns()//1000000

class Stop(Exception):
    pass

class NoRedirect(req.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise Stop('unexpected redirect')

def public(path, **args):
    if path not in {'time','exchangeInfo','ticker/24hr','ticker/bookTicker','klines'}:
        raise Stop('unsupported endpoint')
    url = BASE+path+('?' + urlencode(args) if args else '')
    try:
        with req.build_opener(NoRedirect()).open(url, timeout=6) as f:
            if int(f.headers.get('x-mbx-used-weight-1m',0)) >= 1500:
                raise Stop('shared API budget')
            return json.load(f)
    except HTTPError as e:
        if e.code==429:
            wait=e.headers.get('Retry-After','0')
            if not wait.isdigit() or int(wait)>900:
                raise Stop('HTTP 429 extended') from e
        if e.code in (403,418,429,451):
            raise Stop('HTTP '+str(e.code)) from e
        raise

def series(rows,t):
    if not isinstance(rows,list) or len(rows)!=95:
        raise ValueError('length')
    c,v=[],[]
    for i,x in enumerate(rows):
        a=t-(95-i)*M
        if not isinstance(x,list) or len(x)<8 or x[0]!=a or x[6]!=a+M-1:
            raise ValueError('gap')
        p,q=float(x[4]),float(x[7])
        if not (0<p<math.inf and 0<=q<math.inf):
            raise ValueError('invalid')
        c.append(p)
        v.append(q)
    return c,v

def motion(c,v):
    def span(x):
        return 100*(max(x)/min(x)-1)
    z=c[-16:]
    band,short=span(z),span(z[-6:])
    steps=[100*abs(b/a-1) for a,b in zip(z,z[1:])]
    burst=short>=.8 and sum(v[-5:])>=max(200000,2*sum(v[-65:-5])/12)
    if (sum(v[-15:])<300000 or sum(s>=.05 for s in steps)<5 or
        sum(s>=.05 for s in steps[-5:])<2 or short<.25 or band<.8 or
        (span(c[-61:])<1.5 and not burst)):
        return None
    drift=100*(z[-1]/z[0]-1)
    score=min(band,4)+min(short,2)+min(sum(steps)-max(steps),3)*.5
    return dict(side=1 if drift/band>=.6 else -1 if drift/band<=-.6 else 0,
                score=score,drift=drift,band=band,q15=sum(v[-15:]),
                path5=[100*(z[i]/z[i-5]-1) for i in (5,10,15)])

def valid(s):
    return isinstance(s,str) and re.fullmatch(r'\w{1,32}USDT',s) and s!='BTCUSDT'

def basket(info,tickers,t):
    allowed={a['symbol'] for a in info['symbols'] if a.get('status')=='TRADING'
             and a.get('contractType')=='PERPETUAL' and a.get('quoteAsset')=='USDT'
             and a.get('underlyingType')=='COIN' and valid(a.get('symbol'))}
    moves={}
    for row in tickers:
        s=row['symbol']
        if s not in allowed or abs(row.get('closeTime',0)-t)>90000:
            continue
        lo,hi,q=map(float,(row['lowPrice'],row['highPrice'],row['quoteVolume']))
        if 0<lo<=hi<math.inf and 0<q<math.inf:
            moves[s]=(hi/lo-1,q)
    if not moves:
        raise ValueError('no current tickers')
    order=sorted(moves)
    i=(t//M*5)%len(order)
    top=sorted(order,key=lambda s:-moves[s][0])[:12]
    cash=sorted(order,key=lambda s:-moves[s][1])[:6]
    return list(dict.fromkeys(top+cash+(order[i:]+order[:i])[:5])),len(order)

def quote(b,seen):
    if not b or not 0<=seen-b['time']<=5000:
        return None
    bid,ask=float(b['bidPrice']),float(b['askPrice'])
    if not 0<bid<=ask<math.inf:
        return None
    return [b['time'],bid,ask,200*(ask-bid)/(ask+bid)]

def connect():
    db=sqlite3.connect(DB, timeout=3)
    db.executescript("""
    PRAGMA synchronous=FULL;
    CREATE TABLE IF NOT EXISTS scans(t INTEGER PRIMARY KEY,observed INTEGER NOT NULL,decision TEXT NOT NULL,details TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS trades(t INTEGER PRIMARY KEY REFERENCES scans(t),symbol TEXT NOT NULL,
      side INTEGER NOT NULL CHECK(side IN(1,-1)), status TEXT NOT NULL CHECK(status IN('planned','entered','closed','gap')),
      entry REAL,exit REAL,net REAL,planned_at INTEGER NOT NULL CHECK(planned_at>=t AND planned_at<t+60000),
      entry_at INTEGER,exit_at INTEGER,finished_at INTEGER,
      CHECK(entry_at IS NULL OR entry_at>=t+120000),
      CHECK(exit_at IS NULL OR exit_at>=t+300000),
      CHECK(status!='closed' OR (entry_at IS NOT NULL AND exit_at IS NOT NULL AND finished_at>=exit_at)));
    CREATE UNIQUE INDEX IF NOT EXISTS one_pending ON trades((1)) WHERE status IN ('planned','entered');
    CREATE TABLE IF NOT EXISTS fills(t INTEGER,kind TEXT,boundary INTEGER,observed INTEGER,price REAL,book TEXT,
      PRIMARY KEY(t,kind));
    PRAGMA foreign_keys=ON;
    """)
    return db

def pending(db):
    return db.execute("SELECT t,symbol,side,entry FROM trades WHERE status IN ('planned','entered')").fetchone()

def settle(db,t,seen,bars,books,clock):
    x=pending(db)
    if not x:
        return
    start,s,d,entry=x
    for kind,at in [('entry',start+2*M),('exit',start+5*M)]:
        if kind=='entry' and entry is not None:
            continue
        if t<at:
            return
        if t-at>=95*M:
            db.execute("UPDATE trades SET status='gap',finished_at=? WHERE t=?",(clock(),start))
            return
        if s not in bars:
            return
        value=bars[s][0][94-(t-at)//M]
        book=quote(books.get(s),seen) if t==at and seen<t+M else None
        db.execute("INSERT INTO fills VALUES(?,?,?,?,?,?)",(start,kind,at,seen,value,json.dumps(book)))
        if kind=='entry':
            entry=value
            db.execute("UPDATE trades SET entry=?,status='entered',entry_at=? WHERE t=?",(entry,clock(),start))
        else:
            ratio=value/entry
            net=100*(d*(ratio-1)-.0007*(1+ratio))
            finished=clock()
            db.execute("UPDATE trades SET exit=?,net=?,status='closed',exit_at=?,finished_at=? WHERE t=?",
                       (value,net,finished,finished,start))

def record(db,t,seen,universe,names,bars,books,clock=None):
    if clock is None:
        clock=lambda:seen
    if t%M or seen<t:
        raise ValueError('clock')
    with db:
        db.execute('BEGIN IMMEDIATE')
        last=db.execute('SELECT max(t) FROM scans').fetchone()[0]
        if last and t<=last:
            return 'duplicate'
        settle(db,t,seen,bars,books,clock)
        detail,eligible={},[]
        for s in names:
            if not valid(s):
                continue
            if s not in bars:
                detail[s]='missing'
                continue
            v=motion(*bars[s])
            if not v:
                detail[s]='quiet'
                continue
            b=quote(books.get(s),seen)
            detail[s]={**v,'book':b}
            if v['side'] and b and b[3]<=.05:
                eligible.append((-v['score'],s,v['side']))
        eligible.sort()
        decision=('hold' if pending(db) else 'stale' if seen>=t+M else
                  'partial' if not names or len(bars)<len(names)*.8 else
                  'plan' if eligible else 'skip')
        details=dict(universe=universe,missing_minutes=(t-last)//M-1 if last else 0,
                     candidates=detail,rank=[x[1] for x in eligible])
        if decision=='plan':
            best,s,side=eligible[0]
            v=detail[s]
            details.update(symbol=s,side=side,drift=v['drift'],band=v['band'],score=v['score'],
                           ties=[name for score,name,d in eligible if score==best],delta5=v['path5'][-1])
            planned_at=clock()
            if not seen<=planned_at<t+M:
                decision='stale'
        db.execute('INSERT INTO scans VALUES(?,?,?,?)',(t,seen,decision,json.dumps(details,allow_nan=False)))
        if decision=='plan':
            db.execute("INSERT INTO trades(t,symbol,side,status,planned_at) VALUES(?,?,?,'planned',?)",(t,s,side,planned_at))
    return decision

def tick(db,api=public,clock=now):
    stamp=api('time')['serverTime']
    if abs(stamp-clock())>4000:
        raise ValueError('clock offset')
    t=stamp//M*M
    last=db.execute('SELECT max(t) FROM scans').fetchone()[0]
    if last is not None and last>=t:
        return 'duplicate'
    names,n=basket(api('exchangeInfo'),api('ticker/24hr'),t)
    old=pending(db)
    if old and old[1] not in names:
        names.insert(0,old[1])
    def read(s):
        try:
            return series(api('klines',symbol=s,interval='1m',endTime=t-1,limit=95),t)
        except (URLError,TimeoutError,ValueError,TypeError):
            return None
    bars={}
    with futures.ThreadPoolExecutor(5) as pool:
        for i in range(0,len(names),5):
            if clock()>=t+42000:
                break
            batch=names[i:i+5]
            for s,a in zip(batch,pool.map(read,batch)):
                if a:
                    bars[s]=a
    books={x['symbol']:x for x in api('ticker/bookTicker') if x['symbol'] in names}
    if not any(quote(b,clock()) for b in books.values()):
        raise ValueError('no recent book')
    return record(db,t,clock(),n,names,bars,books,clock)

def report():
    db=sqlite3.connect('file:paper.sqlite?mode=ro',uri=True)
    last=db.execute('SELECT t,observed,decision FROM scans ORDER BY t DESC LIMIT 1').fetchone()
    counts=dict(db.execute('SELECT status,count(*) FROM trades GROUP BY status'))
    if not last:
        raise ValueError('empty journal')
    detail=json.loads(db.execute('SELECT details FROM scans WHERE t=?',(last[0],)).fetchone()[0])
    candidates=detail['candidates']
    print('ENOT24 '+json.dumps(dict(last=last,counts=counts,checked=sum(x!='missing' for x in candidates.values()),
        total=len(candidates),rows=db.execute('SELECT t,symbol,side,status,entry,exit,net FROM trades ORDER BY t DESC LIMIT 5').fetchall())))

def main():
    if sys.argv[1:]==['status']:
        report()
        return
    paused=Path('PAUSED')
    if paused.exists():
        if paused.read_text() not in ('shared API budget','storage guard','HTTP 429') or time.time()-paused.stat().st_mtime<900:
            raise SystemExit(78)
        paused.unlink()
    try:
        if shutil.disk_usage('.').free < 8*GIB or (Path(DB).exists() and Path(DB).stat().st_size>=GIB):
            raise Stop('storage guard')
        db=connect()
        tick(db)
        db.close()
        report()
    except Stop as exc:
        Path('PAUSED').write_text(str(exc))
        print(exc,file=sys.stderr)
        raise SystemExit(78)

if __name__=='__main__':
    main()
