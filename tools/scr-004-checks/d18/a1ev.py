import sys,csv,io,zipfile,datetime as dt,collections
S=sys.argv[1]; sys.path.insert(0,S+'/a1run/code/tools/a1'); import detector as A
u=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%d.%m %H:%M')
ms=lambda *a:int(dt.datetime(*a,tzinfo=dt.timezone.utc).timestamp()*1000)
raw=[]
for m in range(2,6):
    with zipfile.ZipFile(f'{S}/a1run/zip/ETHUSDT-15m-2025-{m:02d}.zip') as z: raw+=[r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r[0].isdigit()]
d=A.Detector('ETHUSDT'); ev=[e for r in raw for e in d.feed(A.bar(int(r[0]),*r[1:5]))]
keys={e['key'] for e in ev if ms(2025,5,17,12)<=e['T']<=ms(2025,5,19,12)}
for e in ev:
    if e['key'] in keys: print(e['kind'],e['side'],u(e['T']),e.get('reason',''),'зона',e.get('zone'),'fvg',e.get('fvg'),{k:(str(v)) for k,v in e.items() if k not in('kind','side','T','zone','fvg','reason','key')},'ключ',e['key'][2:],u(e['key'][3]))
