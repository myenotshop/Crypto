"""Blind test. Expected values come only from rules/*.md + INTERFACE.md. Before writing, only signatures, constants,
requested URLs and black-box calls were seen (closing-time convention: close = start+step-1). No source was read."""
import sys,os,io,random,math,zipfile,hashlib,tempfile,shutil,collections,copy,urllib.error,urllib.parse,re,contextlib,time
sys.dont_write_bytecode=True
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'box'))
import candles as C
M=60000;H=3600000;D=24*H
SZ={'1m':M,'3m':3*M,'5m':5*M,'15m':15*M,'1h':H,'4h':4*H,'1d':D}
T0=1704067200000
N=collections.Counter(); BAD=collections.defaultdict(list)
def note(tag,ok,info=''):
    N[tag]+=1
    if not ok: BAD[tag].append(info)
def call(f,*a,**k):
    try: return ('ok',)+tuple(f(*a,**k))
    except C.Refused as e: return ('refused',e.code,e.at)
    except Exception as e: return ('CRASH',type(e).__name__,str(e)[:80])
def candle(R,t,s,v=None):
    o,c=R.randint(100,200),R.randint(100,200)
    return [t,float(o),float(max(o,c)+R.randint(0,9)),float(min(o,c)-R.randint(0,9)),float(c),float(R.randint(1,999) if v is None else v),t+s-1]
def series(R,s,a,b): return [candle(R,t,s) for t in range(a,b,s)]
fin=lambda x:isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
# ---------- oracle: candles. returns ('ok',rows,rep) / ('refused',why) / None = rules silent
def oracle(raw,frame,a,b,now,listed=None,ended=None):
    s=SZ[frame]
    if now<b: return ('refused','unclosed')
    ins=[r for r in raw if r[0]<b]
    if [r[0]>=b for r in raw]!=sorted(r[0]>=b for r in raw): return None
    if any(r[0]<a for r in ins): return ('refused','outside')
    out=[];cop=0;prev=None
    for r in ins:
        t,o,h,l,c,v,e=r
        if t%s: return ('refused','grid')
        if e!=t+s-1: return ('refused','close')
        if not all(map(fin,(o,h,l,c,v))) or l<=0 or h<max(o,c) or l>min(o,c) or v<0: return ('refused','values')
        if prev is not None and t<=prev[0]:
            if t==prev[0] and r==prev: cop+=1; continue
            return ('refused','order/conflict')
        out.append(r);prev=r
    part=0;lo=a
    if listed is not None and listed>a:
        lo=-(-listed//s)*s; fl=listed//s*s
        if out and out[0][0]<lo:
            if out[0][0]!=fl: return ('refused','before listing')
            out=out[1:];part=1
            if out and out[0][0]<lo: return ('refused','before listing')
        elif fl<lo: return None
    dead=0;hi=b
    if ended is not None and ended<b:
        hi=((ended-1)//s+1)*s
        tail=[r for r in out if r[0]>=hi]
        if any(r[5] for r in tail): return ('refused','trade after end')
        if len(tail)!=(b-hi)//s: return None
        dead=len(tail);out=out[:len(out)-dead]
        if out and out[-1][5]==0: return None
    if lo>=hi or [r[0] for r in out]!=list(range(lo,hi,s)): return ('refused','incomplete')
    run=best=0
    for r in out:
        run=0 if r[5] else run+s; best=max(best,run)
        if run>=D: return ('refused','idle')
    return ('ok',[r[:6] for r in out],dict(bars=len(out),copies_removed=cop,partial_listing_removed=part,dead_removed=dead,longest_idle_hours=best/H,first=lo))
def chk(tag,raw,frame,a,b,now,listed=None,ended=None,info=''):
    e=oracle(raw,frame,a,b,now,listed,ended)
    before=copy.deepcopy(raw)
    g=call(C.complete,raw,frame,a,b,now,listed,ended)
    note('input-not-mutated',repr(before)==repr(raw),tag)
    if g[0]=='CRASH': note('no-crash',False,(tag,info,g))
    if e is None: N['rules-silent']+=1;return g
    ok=e[0]==g[0] or (e[0]=='refused' and g[0]=='CRASH')
    if ok and e[0]=='ok': ok=e[1]==g[1] and all(abs(g[2][k]-v)<.01 for k,v in e[2].items())
    note(tag,ok,(frame,info,'expected',e[0],e[1] if e[0]=='refused' else e[2],'got',g[0],g[1:] if g[0]!='ok' else {k:g[2].get(k) for k in ('bars','copies_removed','partial_listing_removed','dead_removed','longest_idle_hours','first')}))
    return g
def distort(R,r,s):
    r=list(r);k=R.randrange(12)
    if k==0:r[0]+=R.choice([1,-1,999]);n='time'
    elif k==1:r[6]+=R.choice([1,-1,-M]);n='close'
    elif k==2:r[5]=-r[5]-1;n='negvol'
    elif k==3:r[R.randint(1,5)]=float('nan');n='nan'
    elif k==4:r[R.randint(1,5)]=float('inf');n='inf'
    elif k==5:r[2]=min(r[1],r[4])-20;n='H below body'
    elif k==6:r[3]=max(r[1],r[4])+1;r[2]=r[3]+1;n='L above body'
    elif k==7:r[3]=0.;n='zero low'
    elif k==8:r[1]=-5.;n='neg open'
    elif k==9:r[0]-=s;r[6]-=s;n='shift back'
    elif k==10:r[0]+=s;r[6]+=s;n='shift fwd'
    else:r[2]=min(r[1],r[4])+(-1 if r[1]==r[4] else 0);r[2]-=0.5;n='H low'
    return r,n
def candles_tests():
    R=random.Random(1)
    for f,s in SZ.items():
        n=24 if s<D else 12
        a=T0;b=a+n*s;raw=series(R,s,a,b)
        chk('clean',raw,f,a,b,b)
        for i in range(n):
            chk('drop-each',raw[:i]+raw[i+1:],f,a,b,b,info=i)
            chk('copy-each',raw[:i+1]+raw[i:],f,a,b,b,info=i)
            for _ in range(8):
                x,k=distort(R,raw[i],s); chk('distort:'+k,raw[:i]+[x]+raw[i+1:],f,a,b,b,info=(i,k))
            y=list(raw[i]);y[5]+=1; chk('conflict-each',raw[:i+1]+[y]+raw[i+1:],f,a,b,b,info=i)
            if i: z=raw[:];z[i-1],z[i]=z[i],z[i-1];chk('swap-each',z,f,a,b,b,info=i)
        for k in (1,2,n//2,n-1,n):
            chk('cut-head',raw[k:],f,a,b,b,info=k);chk('cut-tail',raw[:n-k],f,a,b,b,info=k)
        for d in (-s,-M,-1,0,1,s): chk('now-boundary',raw,f,a,b,b+d,info=d)
    for q in range(4000):   # random combinations
        f=R.choice(list(SZ));s=SZ[f];n=R.randint(1,40);a=T0+R.randint(0,50)*D;b=a+n*s
        raw=series(R,s,a,b+R.randint(0,3)*s);listed=ended=None;ops=[]
        if R.random()<.4: listed=a+R.randint(-3*s//M,n*s//M)*M;ops.append(('listed',(listed-a)/M))
        if listed and R.random()<.8: raw=[r for r in raw if r[0]+s>listed]
        if R.random()<.4:
            ended=a+R.randint(1,n*s//M)*M;ops.append(('ended',(ended-a)/M))
            for r in raw:
                if r[0]>=ended: r[5]=0.;r[1]=r[2]=r[3]=r[4]=100.
        if R.random()<.3 and raw:
            i=R.randrange(len(raw));z=R.randint(1,30)
            for r in raw[i:i+z]: r[5]=0.
            ops.append(('zero',i,z))
        for _ in range(R.choice([0,0,1,1,2])):
            if not raw:break
            i=R.randrange(len(raw));k=R.randrange(5);ops.append((k,i))
            if k==0:raw=raw[:i]+raw[i+1:]
            elif k==1:raw=raw[:i+1]+raw[i:]
            elif k==2:raw[i]=distort(R,raw[i],s)[0]
            elif k==3:x=list(raw[i]);x[5]+=7;raw=raw[:i]+[x]+raw[i:]
            else:raw=raw[:i+1]+[list(raw[i])]*2+raw[i+1:]
        chk('random',raw,f,a,b,b+R.choice([0,0,0,1,D]),listed,ended,info=(q,n,ops))
    # listing at every minute around a boundary
    for f in ('15m','1h','1m','1d'):
        s=SZ[f];a=T0;b=a+10*s;full=series(R,s,a,b)
        for off in ([0,1,2,s//M-1,s//M,s//M+1,3*s//M,9*s//M,9*s//M+1,10*s//M,11*s//M,-1]):
            L=a+off*M
            chk('listing',[r for r in full if r[0]+s>L],f,a,b,b,L,info=off)
            chk('listing-extra-early',[r for r in full if r[0]+s>L-s],f,a,b,b,L,info=off)
            chk('listing-late-start',[r for r in full if r[0]>=-(-L//s)*s+s],f,a,b,b,L,info=off)
        chk('listing-unconfirmed',full[3:],f,a,b,b)
    # ended everywhere, 15m and 1h
    for f in ('15m','1h','1m'):
        s=SZ[f];n=40;a=T0;b=a+n*s
        for m in (1,s//M,s//M+1,5*s//M,5*s//M+1,5*s//M+s//M-1 or 1,(n-1)*s//M,(n-1)*s//M+1,n*s//M):
            E=a+m*M;raw=series(R,s,a,b)
            for r in raw:
                if r[0]>=E:r[5]=0.
            chk('ended',raw,f,a,b,b,None,E,info=m)
            z=copy.deepcopy(raw)
            if z[-1][5]==0: z[-1][5]=1.;chk('ended-trade-after',z,f,a,b,b,None,E,info=m)
            k=(E-1-a)//s
            chk('ended-missing-before',raw[:k]+raw[k+1:],f,a,b,b,None,E,info=m)
            if k: chk('ended-missing-before',raw[1:],f,a,b,b,None,E,info=m)
    # idle
    for f in ('1m','3m','5m','15m','1h','4h','1d'):
        s=SZ[f];k=D//s;n=3*k+5;a=T0;b=a+n*s;base=series(R,s,a,b)
        for z in (k-1,k,k+1):
            for i in (0,1,k,n-z-1,n-z):
                raw=[list(r) for r in base]
                for r in raw[i:i+z]:r[5]=0.
                g=chk('idle',raw,f,a,b,b,info=(i,z))
                if z>=k: note('idle-at',g[0]=='refused' and g[2]==a+i*s,(f,i,z,g[:3]))
                E=a+(i)*s
                if i and i+z==n and z>=k: chk('idle-resolved-by-ended',raw,f,a,b,b,None,E,info=(i,z))
        # resumed trade + claimed end
        raw=[list(r) for r in base]
        for r in raw[1:1+k]:r[5]=0.
        chk('idle-resumed',raw,f,a,b,b,None,a+s)
        # two sub-24h idles separated by one trade
        if k>1:
            raw=[list(r) for r in base]
            for j in range(1,2*k): raw[j][5]=0.
            raw[k][5]=1.;chk('idle-two-runs',raw,f,a,b,b)
def lookahead():
    R=random.Random(2)
    for q in range(1500):
        f=R.choice(['1m','15m','1h','4h','1d']);s=SZ[f];n=R.randint(3,30);a=T0;b=a+n*s;raw=series(R,s,a,b)
        k=R.randint(1,n-1);T=a+k*s;listed=None
        if R.random()<.3: listed=a+R.randint(1,max(1,k*s//M-1))*M;raw=[r for r in raw if r[0]+s>listed]
        p=[r for r in raw if r[0]<T];tail=[r for r in raw if r[0]>=T];kind=R.randrange(8)
        if kind==0:tail=[]
        elif kind==1:tail=[distort(R,r,s)[0] for r in tail]
        elif kind==2:R.shuffle(tail)
        elif kind==3:tail=tail+tail
        elif kind==4:tail=[r[:5]+[0.,r[6]] for r in tail]
        elif kind==5:tail=tail[1:]
        elif kind==6:tail=[[r[0]]+[None]*5+[r[6]] for r in tail]
        else:tail=[[r[0],1e9,1e9,1e9,1e9,-1,0] for r in tail]
        if kind==1 and any(r[0]<T for r in tail): tail=[r for r in tail if r[0]>=T]
        for now in (T,b):
            x=call(C.complete,raw,f,a,T,now,listed);y=call(C.complete,p+tail,f,a,T,now,listed);z=call(C.complete,p,f,a,T,now,listed)
            note('lookahead-candles',repr(x)==repr(y)==repr(z),(q,f,k,n,'kind',kind,'now',now-T,listed and (listed-a)/M,x[0],y[:1]+(y[1:] if y[0]!='ok' else ()),z[0]))
        six=[r[:6] for r in raw]
        for now in (T,T-1,T+1,T+R.randint(-s,s)):
            e=[r for r in six if r[0]+s<=now];g=call(lambda:(C.available(six,f,now),))
            note('available',g[0]=='ok' and list(g[1])==e,(f,now-T,g[0]))
def group_tests():
    R=random.Random(3);fr=list(SZ)
    for q in range(700):
        a,b=sorted(R.sample(range(7),2));f,F=fr[a],fr[b];s,S=SZ[f],SZ[F]
        if S%s or (S//s>300 and R.random()<.9):continue
        k=S//s;off=R.randint(0,k);n=R.randint(1,4*k+3)if k<300 else R.randint(k,2*k+50)
        rows=[r[:6] for r in series(R,s,T0+off*s,T0+(off+n)*s)];gap=R.random()<.3 and n>3
        if gap: rows.pop(R.randint(1,n-2))
        by=collections.OrderedDict()
        for r in rows:by.setdefault(r[0]//S*S,[]).append(r)
        e=[[t,x[0][1],max(r[2] for r in x),min(r[3] for r in x),x[-1][4],sum(r[5] for r in x)] for t,x in by.items() if len(x)==k]
        g=call(lambda:(C.group(rows,f,F),))
        note('group-gap(drop or refuse)' if gap else 'group',(g[0]=='ok' and [list(x) for x in g[1]]==e) or (gap and g[0]=='refused'),(q,f,F,off,n,g[:1],len(e)))
        if e and not gap:
            now=e[0][0]+S; g=C.group(C.available(rows,f,now),f,F);h=C.group(C.available(rows,f,now-1),f,F)
            note('group-boundary',[x[0] for x in g]==[e[0][0]] and h==[],(f,F))
# ---------- funding (IDLE.md #5, FUNDING.md with amended rule 2)
def forc(raw,a,b,listed=None):
    out=[];cop=0;uns=[]
    pre=[]
    for r in raw:
        if fin(r[0]) and round(r[0]/H)*H>=b: pre.append(1)
        else:
            if pre:return None
    raw=raw[:len(raw)-len(pre)]
    for t,s,x in raw:
        h=round(t/H)
        if s not in (1,2,4,8) or abs(t-h*H)>1000 or h%s or not fin(x) or abs(x)>=1:return('refused','row')
        if h*H<a:return('refused','outside')
        if out:
            p,ps,px,pt=out[-1]
            if h==p:
                if (pt,ps,px)==(t,s,x):cop+=1;continue
                if px==x: return None if ps==s else ('refused','dup')
                return('refused','conflict')
            if h<p:return('refused','order')
            if ps==s: good=h-p==s
            else: good=h-p==ps or h==(p//s+1)*s
            if not good:return('refused','gap')
            if h-p>min(ps,s):uns.append(h*H)
        out.append((h,s,x,t))
    if not out:return('refused','empty')
    h,s=out[0][:2]
    if listed is None or listed<=a:
        if h*H!=a:return('refused','start')
    else:
        S=s*H
        if listed%S==0 and h*H in(listed,listed+S): pass
        elif h*H!=(listed//S+1)*S:return('refused','start')
    if b-out[-1][0]*H>out[-1][1]*H:return('refused','tail')
    return('ok',[(h,x) for h,s,x,t in out],dict(payments=len(out),copies_removed=cop),uns)
def fchk(tag,raw,a,b,listed=None,info=''):
    e=forc(raw,a,b,listed);g=call(C.payments,raw,a,b,listed)
    if g[0]=='CRASH':note('no-crash',False,(tag,info,g))
    if e is None:N['rules-silent']+=1;return
    ok=e[0]==g[0] or(e[0]=='refused' and g[0]=='CRASH')
    if ok and e[0]=='ok': ok=[(round(t/H),x)for t,x in g[1]]==e[1] and all(g[2][k]==v for k,v in e[2].items()) and [round(x/H) for x in g[2]['interval_change_unsure']]==[x//H for x in e[3]]
    note(tag,ok,(info,'expected',e[0],e[1] if e[0]=='refused' else e[2:],'got',g[0],g[1:] if g[0]!='ok' else g[2],'raw',[((r[0]-a)/H if fin(r[0]) else r[0],r[1],r[2]) for r in raw][:14]))
def fgen(R,a,b,changes=.1,jit=90):
    s=R.choice([1,2,4,8]);h=a//H;o=[]
    while h*H<b:
        o.append([h*H+R.randint(0,jit),s,R.randint(-99,99)/1e4])
        if R.random()<changes:
            n=R.choice([1,2,4,8]);c=[(h//n+1)*n]+([h+s] if (h+s)%n==0 else []);h=R.choice(c);s=n
        else:h+=s
    return o
def funding_tests():
    R=random.Random(4)
    for q in range(6000):
        a=T0+R.randint(0,9)*D;b=a+R.randint(1,6)*8*H;raw=fgen(R,a,b,R.choice([0,.1,.4]));L=None;ops=[]
        if R.random()<.25:
            L=a+R.randint(1,(b-a)//M-1)*M;raw=[r for r in raw if r[0]>=L]
        for _ in range(R.choice([0,1,1,2])):
            if not raw:break
            i=R.randrange(len(raw));k=R.randrange(11);ops.append((k,i));x=list(raw[i])
            if k==0:raw=raw[:i]+raw[i+1:]
            elif k==1:raw=raw[:i+1]+raw[i:]
            elif k==2:x[2]+=.01;raw=raw[:i+1]+[x]+raw[i+1:]
            elif k==3:x[0]+=R.choice([1001,2000,-1500,H//2]);raw[i]=x
            elif k==4:x[1]=R.choice([1,2,3,4,8,16,0]);raw[i]=x
            elif k==5:x[2]=R.choice([1.,-1.,1.5,float('nan'),float('inf')]);raw[i]=x
            elif k==6 and i:raw[i-1],raw[i]=raw[i],raw[i-1]
            elif k==7:x[0]=round(x[0]/H)*H+R.choice([-1000,1000,999]);raw[i]=x
            elif k==8:x[0]+=H*R.choice([-1,1,2]);raw[i]=x
            elif k==9:raw=raw[:-1]
            else:raw=raw[1:]
        fchk('funding',raw,a,b,L,info=(q,(b-a)/H,L and (L-a)/H,ops))
    # exhaustive: all pairs of steps, all distances
    for s in(1,2,4,8):
        for n in(1,2,4,8):
            for p in range(0,24,s):
                for d in range(1,17):
                    raw=[[T0+h*H,s,.01] for h in range(0,p+1,s)];h=p+d
                    raw+=[[T0+x*H,n,.02] for x in range(h,32,n)]
                    fchk('funding-change',raw,T0,T0+32*H,info=(s,n,p,d))
    for q in range(1500):
        a=T0;b=a+6*8*H;raw=fgen(R,a,b,.2);T=a+R.randint(1,47)*H
        p=[r for r in raw if round(r[0]/H)*H<T];t=[list(r)for r in raw if round(r[0]/H)*H>=T];k=R.randrange(6)
        if k==0:t=[]
        elif k==1:t=[[r[0],3,9.]for r in t]
        elif k==2:R.shuffle(t)
        elif k==3:t=t+t
        elif k==4:t=[[r[0]+R.randint(0,H-1),r[1],None]for r in t]
        else:t=[[r[0]//H*H-R.randint(1,60),r[1],.5]for r in t]
        x=call(C.payments,raw,a,T);y=call(C.payments,p+t,a,T);z=call(C.payments,p,a,T)
        note('lookahead-funding' if k!=5 else 'lookahead-funding-jitter-before-hour',repr(x)==repr(y)==repr(z),(q,k,(T-a)/H,x[:1],y[:1]+(y[1:] if y[0]!='ok' else ()),z[:1]))
# ---------- file writing and death, fake archive
F0,F1=1706745600000,1709251200000            # Feb 2024 (29 days)
MAR=1711929600000
def zipd(name,rows,head):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',zipfile.ZIP_STORED)as z:z.writestr(name,head+'\n'+'\n'.join(','.join(map(str,r))for r in rows)+'\n')
    return b.getvalue()
KH='open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore'
def mkey(t):y,m=time.gmtime(t/1000)[:2];return '%d-%02d'%(y,m)
class World:
    def __init__(s):s.f={};s.calls=0;s.boom=None
    def coin(s,sym,a,b,trade=lambda i:1,months=('2024-02',),frame='15m',cut_m1=None,fund_until=None,mut=None,mutf=None):
        """minute i trades trade(i)>0; a..b absolute existence of archive"""
        ms=[]
        for i in range((b-a)//M):
            t=a+i*M;v=trade(i);p=100+(i*7919%13)/10;ms.append([t,p,p+1,p-1,p+.5,v,t+M-1])
        S=SZ[frame];big={}
        for r in ms:
            k=r[0]//S*S;x=big.get(k)
            if x is None:big[k]=[k,r[1],r[2],r[3],r[4],r[5],k+S-1]
            else:x[2]=max(x[2],r[2]);x[3]=min(x[3],r[3]);x[4]=r[4];x[5]+=r[5]
        big=[big[k]for k in sorted(big)]
        if mut:big=mut(big)
        fr=[[t+3,8,0.0001]for t in range(-(-a//(8*H))*8*H,b,8*H) if fund_until is None or t<=fund_until]
        if mutf:fr=mutf(fr)
        if cut_m1:ms=[r for r in ms if r[0]<cut_m1]
        for m in months:
            for fm,rows in(('1m',ms),(frame,big)):
                rr=[[r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[5]*r[4],1,0,0,0]for r in rows if mkey(r[0])==m]
                if rr:s.put(f'klines/{sym}/{fm}/{sym}-{fm}-{m}',rr,KH)
            rr=[r for r in fr if mkey(r[0])==m]
            if rr:s.put(f'fundingRate/{sym}/{sym}-fundingRate-{m}',rr,'calc_time,funding_interval_hours,last_funding_rate')
        return big,fr
    def put(s,key,rows,head):
        n=key.split('/')[-1];z=zipd(n+'.csv',rows,head);k='data/futures/um/monthly/'+key+'.zip'
        s.f[k]=z;s.f[k+'.CHECKSUM']=(hashlib.sha256(z).hexdigest()+'  '+n+'.zip\n').encode()
    def read(s,url):
        s.calls+=1
        if s.boom==s.calls:raise urllib.error.URLError('injected')
        if url.startswith(C.INDEX):
            q=urllib.parse.parse_qs(urllib.parse.urlparse(url).query);p=q['prefix'][0];mx=int(q.get('max-keys',['1000'])[0]);mk=q.get('marker',[''])[0]
            ks=sorted(k for k in s.f if k.startswith(p)and k>mk);cutt=len(ks)>mx
            return('<?xml version="1.0" encoding="UTF-8"?><ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><Name>data.binance.vision</Name><Prefix>%s</Prefix><MaxKeys>%d</MaxKeys><IsTruncated>%s</IsTruncated>%s</ListBucketResult>'%(p,mx,str(cutt).lower(),''.join('<Contents><Key>%s</Key><Size>1</Size></Contents>'%k for k in ks[:mx]))).encode()
        k=url.split('data.binance.vision/',1)[1]
        if k not in s.f:raise urllib.error.HTTPError(url,404,'Not Found',{},None)
        return s.f[k]
def tree(d):return {os.path.relpath(os.path.join(r,x),d):open(os.path.join(r,x),'rb').read()for r,_,fs in os.walk(d)for x in fs}
def runmain(w,syms,folder,first='2024-02',last='2024-02',frame='15m'):
    C.read=w.read;w.calls=0
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        try:r=C.main(','.join(syms),frame,first,last,folder)
        except SystemExit as e:return('refused' if e.code else 'ok',e.code)
        except C.Refused as e:return('refused',e.code,e.at)
        except Exception as e:return('CRASH',type(e).__name__,str(e)[:100])
    return('ok',r)
def io_tests():
    tmp=tempfile.mkdtemp(dir=HERE)
    try:
        w=World();w.coin('AAAUSDT',F0,F1);w.coin('BBBUSDT',F0,F1)
        d=os.path.join(tmp,'x');g=runmain(w,['AAAUSDT','BBBUSDT'],d);ncalls=w.calls
        good=tree(d) if os.path.isdir(d) else {}
        note('io-good',g[0]=='ok' and any('AAA'in k for k in good)and any('BBB'in k for k in good),(g,list(good)))
        def bad(tag,w2,syms=('AAAUSDT','BBBUSDT')):
            g=runmain(w2,syms,d);note('io-refuse:'+tag,g[0]!='ok',g);note('io-old-intact:'+tag,tree(d)==good,(g,sorted(tree(d))))
            f=os.path.join(tmp,'fresh');g=runmain(w2,syms,f);note('io-nothing-written:'+tag,not os.path.isdir(f)or not tree(f),(g,os.path.isdir(f)and sorted(tree(f))));shutil.rmtree(f,1)
        def var(**k):w2=World();w2.f=dict(w.f);w2.coin('BBBUSDT',F0,F1,**k);return w2
        bad('gap',var(mut=lambda b:b[:50]+b[51:]))
        bad('tail',var(mut=lambda b:b[:-1]));bad('head',var(mut=lambda b:b[1:]))
        bad('negvol',var(mut=lambda b:b[:5]+[b[5][:5]+[-1,b[5][6]]]+b[6:]))
        bad('conflict',var(mut=lambda b:b[:5]+[b[5][:5]+[77,b[5][6]]]+b[5:]))
        bad('funding-gap',var(mutf=lambda f:f[:9]+f[10:]));bad('funding-rate',var(mutf=lambda f:f[:9]+[[f[9][0],8,2.]]+f[10:]))
        w2=World();w2.f=dict(w.f);k=[k for k in w2.f if 'BBBUSDT-15m'in k and k.endswith('zip')][0];z=bytearray(w2.f[k]);z[len(z)//2]^=1;w2.f[k]=bytes(z);bad('checksum',w2)
        for part in('15m-2024-02.zip','fundingRate-2024-02.zip'):
            w2=World();w2.f={k:v for k,v in w.f.items()if not('BBB'in k and part in k)};bad('missing-'+part[:7],w2)
        for i in range(1,ncalls+1):
            w2=World();w2.f=w.f;w2.boom=i;f=os.path.join(tmp,'b%d'%i);runmain(w2,['AAAUSDT','BBBUSDT'],f)
            note('io-read-failure',not os.path.isdir(f)or not tree(f)or tree(f)==good,(i,));w2.boom=i;C.read=w2.read;runmain(w2,['AAAUSDT','BBBUSDT'],d);note('io-read-failure-old',tree(d)==good,i)
        # death: last trade = minute n-1 => ended = F0+n*M
        tot=(F1-F0)//M
        for label,n,kw,exp in(
            ('exact24h',tot-1440,{},'ok'),('24h-1min',tot-1439,{},'refused'),('mid-candle',tot-3000-7,{},'ok'),('alive',tot,{},'refused'),
            ('archive-cut-24h',5000,dict(cut_m1=F0+(5000+1440)*M),None),('archive-cut-23h59',5000,dict(cut_m1=F0+(5000+1439)*M),'refused'),('first-minute-only',1,{},'ok')):
            w2=World();w2.coin('DDDUSDT',F0,F1,trade=lambda i:int(i<n),fund_until=F0+n*M,**kw);C.read=w2.read
            g=call(lambda:(C.death('DDDUSDT','2024-02','2024-02'),))
            if exp:note('death:'+label,g[0]==exp and(exp!='ok'or g[1]==F0+n*M),(g,'expected',exp,F0+n*M))
            else:print('  info',label,g)
        w2=World();w2.coin('DDDUSDT',F0,F1,trade=lambda i:int(i<5000 or i==tot-1));C.read=w2.read
        g=call(lambda:(C.death('DDDUSDT','2024-02','2024-02'),));note('death:resumed',g[0]=='refused',g)
        n=20000-7;w2=World();w2.f=dict(w.f);w2.coin('DDDUSDT',F0,F1,trade=lambda i:int(i<n),fund_until=F0+n*M)
        f=os.path.join(tmp,'dead');g=runmain(w2,['AAAUSDT','DDDUSDT'],f);t=tree(f)if os.path.isdir(f)else{};note('io-delisted-accepted',g[0]=='ok'and any('DDD'in k for k in t),(g,sorted(t)))
        n2=n;w2=World();w2.coin('DDDUSDT',F0,F1,trade=lambda i:int(i<n2 or i==tot-1));f=os.path.join(tmp,'dead2');g=runmain(w2,['DDDUSDT'],f);note('io-idle-resumed-refused',g[0]!='ok'and(not os.path.isdir(f)or not tree(f)),g)
        L=F0+(5*1440+67)*M;w2=World();w2.coin('LLLUSDT',L,F1);f=os.path.join(tmp,'list');g=runmain(w2,['LLLUSDT'],f);t=tree(f)if os.path.isdir(f)else{};note('io-listed-accepted',g[0]=='ok'and bool(t),(g,sorted(t)))
        w2=World();w2.coin('LLLUSDT',L,F1,mut=lambda b:b[2:]);f=os.path.join(tmp,'list2');g=runmain(w2,['LLLUSDT'],f);note('io-listed-gap-refused',g[0]!='ok',g)
    finally:shutil.rmtree(tmp,1)
if __name__=='__main__':
    t=time.time()
    for f in(candles_tests,lookahead,group_tests,funding_tests,io_tests):
        try:f()
        except Exception:
            import traceback;print('HARNESS ERROR',f.__name__);traceback.print_exc()
    print('checks',sum(v for k,v in N.items()),'silent',N['rules-silent'],'sec',round(time.time()-t,1))
    for k in sorted(N):
        if k!='rules-silent':print(('FAIL ' if BAD[k] else 'ok   ')+k,N[k],'bad',len(BAD[k]))
    for k in BAD:
        for x in BAD[k][:4]:print('---',k,str(x)[:900])
