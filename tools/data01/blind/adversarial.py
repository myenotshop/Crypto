import blind_test as B,os,shutil,tempfile,io,contextlib,json
from blind_test import *
C=B.C
def bar(t,s,v=5.):return [t,1.,2.,.5,1.,v,t+s-1]
def show(n,g):print(n,'=>',str(g)[:420])
S=900000
show('A1 rows after window end',call(C.complete,[bar(i*S,S) for i in range(3)],'15m',0,2*S,3*S))
show('A2 ended says trade in candle 1, candle volume 0',call(C.complete,[bar(0,S),bar(S,S,0.),bar(2*S,S,0.)],'15m',0,3*S,3*S,None,S+M))
show('A3 dead candle missing',call(C.complete,[bar(0,S),bar(2*S,S,0.)],'15m',0,3*S,3*S,None,M))
show('A4 partial listing candle absent',call(C.complete,[bar(S,S)],'15m',0,2*S,2*S,M))
show('A5 ended unaligned / before listed',call(C.complete,[bar(0,S)],'15m',0,S,S,None,1))
P=lambda l:[[h*H,s,.0001] for h,s in l]
show('F1 lost 17..23h (1h) at tail',call(C.payments,P([(0,8),(8,8),(16,8)]),0,D))
show('F2 listed 10h; lost 12,16,20 (4h), first seen 24h (8h)',call(C.payments,P([(24,8),(32,8),(40,8)]),0,2*D,10*H))
show('F3 lost 1h run between two 8h',call(C.payments,P([(0,8),(8,8),(16,8)]),0,D))
show('F4 listed 23h, step 8, nothing due',call(C.payments,[],0,D,23*H))
show('F5 next-window payment 5ms early',call(C.payments,P([(0,8),(8,8),(16,8)])+[[D-5,8,.0001]],0,D))
show('F6 payment exactly at listing',call(C.payments,P([(8,8),(16,8)]),0,D,8*H))
show('F7 same hour same rate, ms differ',call(C.payments,[[0,8,.1],[1,8,.1],[8*H,8,.1],[16*H,8,.1]],0,D))
m=[bar(i*M,M,0.) for i in range(2880)];m[0][5]=1.;m[2879][5]=1.
show('I1 1m 2878 idle min',call(C.complete,m,'1m',0,2*D,2*D))
for f in('15m','4h','1d'):
    g=C.group([r[:6] for r in m],'1m',f);show('I1 same data '+f,call(C.complete,[r+[r[0]+SZ[f]-1] for r in g],f,0,2*D,2*D)[:1]+(call(C.complete,[r+[r[0]+SZ[f]-1] for r in g],f,0,2*D,2*D)[-1],))
def rm(w,s,d,**k):
    b=io.StringIO();o=contextlib.redirect_stdout;B.C.read=w.read;w.calls=0
    with o(b):
        try:r=C.main(s,k.pop('frame','15m'),k.pop('first','2024-02'),'2024-02',d)
        except BaseException as e:r=repr(e)[:150]
    return r,b.getvalue()[:400],sorted(os.listdir(d)) if os.path.isdir(d) else None
tmp=tempfile.mkdtemp(dir=B.HERE);J=1704067200000
try:
    n=20000-7
    w=World();w.coin('DDDUSDT',F0,F1,trade=lambda i:int(i<n),fund_until=F0+n*M);show('L1 listed+delisted in one month',rm(w,'DDDUSDT',tmp+'/1'))
    show('L1 death()',call(lambda:(C.death('DDDUSDT','2024-02','2024-02'),)))
    j=(F0-J)//M;w=World();w.coin('DDDUSDT',J,F1,trade=lambda i:int(i<n+j),fund_until=F0+n*M,months=('2024-01','2024-02'))
    show('L2 delisted, listed earlier',rm(w,'DDDUSDT',tmp+'/2'))
    x=json.load(open(tmp+'/2/DDDUSDT.json')) if os.path.exists(tmp+'/2') else None
    if x:print('   rows',len(x['rows']),'expect',-(-n//15),'last funding',x['funding'][-1],'ended',F0+n*M)
    show('L2b window from listing month (Jan..Feb)',rm(w,'DDDUSDT',tmp+'/2b',first='2024-01'))
    w=World();w.coin('EEEUSDT',J,F1,trade=lambda i:.001,months=('2024-01','2024-02'));show('L3 turnover ~0.1 per 15m',rm(w,'EEEUSDT',tmp+'/3'))
    x=json.load(open(tmp+'/3/EEEUSDT.json'));print('   written turnovers',{r[5] for r in x['rows']})
    w=World();w.coin('GGGUSDT',J,F1,months=('2024-01','2024-02'))
    k=[k for k in w.f if '15m-2024-02.zip' in k and k.endswith('zip')][0];w.f[k]=b'junk';w.f[k+'.CHECKSUM']=(hashlib.sha256(b'junk').hexdigest()+' '+k.split('/')[-1]).encode();show('L4 bad zip',rm(w,'GGGUSDT',tmp+'/4'))
    w=World();w.coin('GGGUSDT',J,F1,months=('2024-01','2024-02'))
    rn,dp=os.rename,json.dump
    def die(*a,**k):raise OSError(28,'No space')
    os.rename=die;show('W1 rename fails',rm(w,'GGGUSDT',tmp+'/5'));os.rename=rn
    json.dump=die;show('W2 disk full',rm(w,'GGGUSDT',tmp+'/6'));json.dump=dp
    print('leftovers',[q for q in os.listdir(tmp) if q.startswith('.')])
    for n2 in(0,):
        E=F1-F1%D-20*H;mm=(E-J)//M;w=World();w.coin('HHHUSDT',J,F1,trade=lambda i:int(i<mm),fund_until=E,months=('2024-01','2024-02'));show('L5 delisted 20h before window end',rm(w,'HHHUSDT',tmp+'/7'))
    LL=F1-H;w=World();w.coin('IIIUSDT',LL,F1);show('L6 listed 1h before window end',rm(w,'IIIUSDT',tmp+'/8'))
finally:shutil.rmtree(tmp)
