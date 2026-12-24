import sys,csv,io,zipfile,json,datetime as dt
from decimal import Decimal as D
S=sys.argv[1]; z=zipfile.ZipFile(S+'/oi/zip/ETHUSDT-aggTrades-2025-05-18.zip'); f=io.TextIOWrapper(z.open(z.namelist()[0])); next(f); v={};q={};b={};n={}
for x in csv.reader(f):
    k=int(x[5])//60000; a=D(x[2]); w=a*D(x[1]); v[k]=v.get(k,0)+a; q[k]=q.get(k,0)+w; n[k]=n.get(k,0)+1
    if x[6].strip() in('false','False'): b[k]=b.get(k,0)+w
json.dump({k*60000:[str(v[k]),str(q[k]),str(b.get(k,0)),n[k]] for k in v},open(S+'/oi/second.json','w'))
