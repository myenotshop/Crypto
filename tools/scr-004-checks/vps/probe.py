import sqlite3,json,sys,importlib.util
sp=importlib.util.spec_from_file_location('day',sys.argv[1]);day=importlib.util.module_from_spec(sp);sp.loader.exec_module(day)
A=1798000000000;D=day.DAY;G=1024**3
def base(drift=0,crash=(),oi_frozen=False,back=0):
    db=sqlite3.connect(':memory:');db.executescript('''CREATE TABLE trades(k INTEGER,id INTEGER,t INTEGER,received INTEGER,price TEXT,qty TEXT,maker INTEGER,via TEXT,PRIMARY KEY(k,id)) WITHOUT ROWID;
    CREATE TABLE gaps(k INTEGER,lo INTEGER,hi INTEGER,PRIMARY KEY(k,lo)) WITHOUT ROWID;CREATE TABLE oi(k INTEGER,received INTEGER,t INTEGER,value TEXT,error TEXT,PRIMARY KEY(k,received)) WITHOUT ROWID;CREATE TABLE health(at INTEGER,kind TEXT,detail TEXT);''')
    H=lambda at,k,d:db.execute('INSERT INTO health VALUES(?,?,?)',(at,k,d))
    hb=lambda at:H(at,'health',json.dumps(dict(free=36*G,bytes=10**6+(at-A)//1000,rss=5*10**7)))
    down=lambda t:any(c<=t<c+21000 for c in crash)
    H(A,'start','service');hb(A)
    # после падения отсчёт health идёт от нового старта, как в pilot.mjs
    t=A+60000;cr=sorted(crash)
    while t<=A+D+60000:
        nx=next((c for c in cr if t-60000<c<=t),None)
        if nx: H(nx+21000,'start','service');hb(nx+21000);t=nx+81000;continue
        hb(t);t+=60000
    if not crash: pass
    for i in range(1441):
        at=A+i*60000;off=5 if i<720 else 5+drift
        for m in('spot','um'):H(at,'clock',json.dumps(dict(m=m,rtt=20+(i>0)*(i%7),offset=off)))
    for k in range(12):
        db.executemany('INSERT INTO trades VALUES(?,?,?,?,?,?,?,?)',((k,j+1,(t:=A+j*10000+500),(t+40-(drift if j*10000>=D//2 else 0) if not down(t) else t+30000),'2','3',j%2,'rest' if down(t) else 'ws') for j in range(8650)))
    for k in range(6,12):db.executemany('INSERT INTO oi VALUES(?,?,?,?,?)',((k,A+j*30000+200,(A if oi_frozen else A+j*30000),'5',None) for j in range(2885)))
    return db
for n,kw in(('чистые сутки',{}),('часы VPS ушли вперёд на 300 мс во второй половине',dict(drift=-300)),('12 падений с перезапуском ~21 с',dict(crash=[A+3600000*h+3630000-5000 for h in range(1,13)])),('OI с одной и той же меткой биржи сутки',dict(oi_frozen=True))):
    r=day.report(base(**kw));x=r['series'][0]
    print(n,'| окно',r['window'],'| flags',r['flags'],'| start',r['health_counts'].get('start'),'пауза health',r['longest_heartbeat_gap_ms'],'| p95',x['p95_raw_ms'],'rest',x['rest'],'| offset',r['best_clock_samples_ms']['spot']['offset'],'| OI меток',r['oi'][0]['distinct_exchange_times'],'из',r['oi'][0]['good'])
