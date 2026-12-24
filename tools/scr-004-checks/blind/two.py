import sys,csv,io,zipfile,json,datetime as dt
S,s=sys.argv[1:3]; sys.path.insert(0,S+'/a1run/code/tools/a1'); import detector as A, oracle
b=[]
for m in range(2,6):
    with zipfile.ZipFile(f'{S}/a1run/zip/{s}-15m-2025-{m:02d}.zip') as z: b+=[A.bar(int(r[0]),*r[1:5]) for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r[0].isdigit()]
d=A.Detector(s); ev=[e for m in b for e in d.feed(m)]
k=lambda e:(e['kind'],e['side'],e['T'],e['key'][2],e['key'][3],e.get('reason')); same=sorted(map(k,ev),key=repr)==sorted(oracle.find(b,'long')+oracle.find(b,'short'),key=repr)
g={}
for e in ev: g.setdefault(e['key'],[]).append(e)
out=[]
for key,v in g.items():
    if v[0]['kind']!='sweep': continue
    out.append([s,key[1],v[0]['T'],v[-1].get('reason') or v[-1]['kind'],v[-1]['T'],[e['T'] for e in v if e['kind']=='choch']])
json.dump([len(b),same,out],open(f'{S}/blind/{s}-c.json','w'))
