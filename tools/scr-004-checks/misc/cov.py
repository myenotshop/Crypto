import json,sys,glob,datetime as dt,collections
f=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%d.%m %H:%M:%S')
for p in sorted(glob.glob(sys.argv[1]+'/*.ndjson')):
    R=[];bad=0
    for l in open(p,encoding='utf8'):
        try:R.append(json.loads(l))
        except Exception:bad+=1
    c=collections.Counter(r['kind'] for r in R);ok=[r for r in R if r['kind']=='ok'];Ts=sorted({r['T'] for r in ok})
    print(p.split('/')[-1][-40:],'записей',len(R),dict(c),'испорчено',bad,'границ',len(Ts),f(Ts[0]),f(Ts[-1]),'повторов границ',len(ok)-len(Ts),'версии',collections.Counter((r['rules'] if isinstance(r['rules'],str) else json.dumps(r['rules'])) for r in ok),'строк',sum(len(r['rows']) for r in ok))
    seg=[];s=Ts[0];q=s
    for t in Ts[1:]+[None]:
        if t is None or t-q>300000: seg.append((f(s)[:-3],f(q)[:-3],(q-s)//300000+1)); s=t
        q=t
    print('  отрезки',seg)
r=ok[-1];print({k:(v if not isinstance(v,(list,dict)) or len(str(v))<700 else type(v).__name__+str(len(v))) for k,v in r.items()});print(r['rows'][:2])
