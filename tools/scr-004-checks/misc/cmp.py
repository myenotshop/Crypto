import json,csv,io,zipfile,datetime as dt
E=json.load(open('calc.json'));u=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%H:%M')
L={'ADA','ARB','QNT','TRX','VVV','TRUMP','STRK'}
def K(s):
    z=zipfile.ZipFile(f'zip/fut-{s}.zip');return {int(x[0]):x for x in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if x[0].isdigit()}
n=[]
for e in E:
    k=K(e['s']);T=e['T'];b=[k[T-i*60000] for i in range(5,0,-1)];p=[k[T-i*60000] for i in range(65,5,-1)]
    neg=sum(2*float(x[10])<float(x[7]) for x in b);body=100*(float(b[-1][4])/float(b[0][1])-1);lo=min(float(x[3]) for x in p);above=all(float(x[4])>=lo for x in b);last=float(b[-1][4])>=lo
    her=e['d']<0 and neg>=3 and abs(body)<=.2 and above
    if her:n.append((e['s'],u(T)))
    if her or e['g']=='A' or e['s'][:-4] in L: print(e['s'][:-4],u(T),'мой',e['g'],'d %.2f c %.4f m %.4f порог %.4f c/m %.2f | минут продаж %d тело %.4f все close>=min60 %s последн %s её %s'%(100*e['d'],e['c'],e['m'],-.25*e['m'],e['c']/e['m'],neg,body,above,last,her))
print(len(n),n)
