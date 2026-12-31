"""В62. Преподавательский поиск хода по закрытым 96 барам. Только таблицы адресов."""
from collections import Counter
from datetime import datetime,timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import csv, json, sys

BASE = Path(__file__).resolve().parents[2]
STEP = {'1h':3600,'15m':900}
FILES = {
 'windows2/movement.csv':'9485cbf499102a812e8d5b4e6ce0112209a45f1f1d04736fe2213e8cac9f9d5e',
 'windows2/no_trend.csv':'884fab70a85ff3be8e1da7cfe20d69d74200ed6cec28caa9a680738fa9fefbdb',
 'windows/movement.csv':'99e852307655f340bfd5c94bad2b60b067ff7751739abf4421b55eb752904fa9',
 'windows/range.csv':'a6a916ec81a0d52f10f7050ba58961531191b06371a16ce808cad1a1946e9e88',
 'windows2/counts.csv':'6d56fa54547390e240e0392415fe344274ee3e40da70f7e0321b3e630342f714'
}

def require(ok,why):
    if not ok: raise ValueError(why)

def read(name):
    raw=(BASE/name).read_bytes()
    require(sha256(raw).hexdigest()==FILES[name],name)
    return list(csv.DictReader(raw.decode().splitlines()))

def utc(s):
    return int(datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())

def iso(t):
    return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def sign(x):
    return (x>0)-(x<0)

def filename(k):
    coin,tf,block=k
    return ('older' if block=='older' else '')+coin+tf+'.json'

def load(source):
    series={}
    for r in read('windows2/counts.csv'):
        key = r['coin'],r['tf'],r['block']
        raw=(source/filename(key)).read_bytes()
        require(sha256(raw).hexdigest()==r['sha256_source'],'source '+filename(key))
        b=json.loads(raw,parse_float=Decimal)
        t=b['t']
        def scaled(x):
            a=x*10**8
            require(a==int(a),'precision')
            return int(a)
        bars=[tuple(scaled(v) for v in row) for row in zip(b['h'],b['l'],b['c'])]
        require(len(t)==len(bars)==8000 and t==list(range(t[0],t[0]+8000*STEP[key[1]],STEP[key[1]])),'time')
        require(all(0<l<=c<=h for h,l,c in bars),'price')
        series[key]=(t[0],bars)
    require(len(series)==20,'inputs')
    return series

def directed(w):
    h,l,c=zip(*w)
    d=sign(c[-1]-c[0])
    if not d or d*(max(h[12:])-max(h[:12]))<=0 or d*(min(l[12:])-min(l[:12]))<=0: return 0
    return d if 100*abs(c[-1]-c[0]) >= 42*sum(abs(x-y) for x,y in zip(c,c[1:])) else 0

def measure(w):
    require(len(w)==96,'width')
    c=[z[2] for z in w]
    d=directed(w[72:])
    before=[sign(c[i+23]-c[i]) for i in (0,24,48)]
    ctx=[directed(w[i:i+24]) for i in (0,24,48)]
    signs=sign(c[71]-c[0]),sign(c[-1]-c[0])
    fmt=lambda v: ''.join({-1:'-',0:'0',1:'+'}[i] for i in v)
    row=dict(direction={0:'control',1:'up',-1:'down'}[d],sign72=signs[0],sign96=signs[1],
             prior24=fmt(before),prior_filter=fmt(ctx),eff24='',eff_without='',eff23='',eff22='',
             largest_share='',pair_share='',last2_share='',thirds='',issues='',strict_issues='')
    if not d:
        row.update(issues='control',strict_issues='control')
        return row
    z=[d*(y-x) for x,y in zip(c[72:],c[73:])]
    net=sum(z)
    largest=max(z)
    rem=z.copy()
    rem.remove(largest)
    best2=max(a+b for a,b in zip(z,z[1:]))
    def eff(seq):
        travel=sum(abs(i) for i in seq)
        return (travel>0 and 100*sum(seq)>=42*travel,
                f'{sum(seq)/travel:.5f}' if travel else '')
    tests=[eff(v) for v in (z,rem,z[1:],z[:-2])]
    thirds=[sign(sum(z[i:i+7])) for i in (0,8,16)]
    flags=[]
    if signs!=(d,d) or -d in ctx: flags.append('context')
    if not tests[1][0]: flags.append('largest')
    if not tests[2][0]: flags.append('first')
    if sum(z[:-2])<=0: flags.append('end')
    if 2*max(largest,best2)>=net: flags.append('concentration')
    strict=flags.copy()
    if before!=[d]*3: strict.append('earlier24')
    if thirds!=[1]*3: strict.append('thirds')
    if not tests[3][0]: strict.append('last2')
    if sum(z[-2:])<0: strict.append("closing_pair")
    row.update(eff24=tests[0][1],eff_without=tests[1][1],eff23=tests[2][1],eff22=tests[3][1],
               largest_share=f'{largest/net:.5f}',pair_share=f'{best2/net:.5f}',
               last2_share=f'{sum(z[-2:])/net:.5f}',thirds=fmt(thirds),
               issues='|'.join(flags),strict_issues='|'.join(strict))
    return row

def intervals():
    original=read('windows2/movement.csv')+read('windows2/no_trend.csv')
    all_old=original+read('windows/movement.csv')+read('windows/range.csv')
    require(len(original)==30 and len(all_old)==60,'old windows')
    return original,[(utc(x['start_utc']),utc(x['end_exclusive_utc'])) for x in all_old]

def details(s,e,key,w):
    coin,tf,block=key
    return dict(instrument=coin+'USDT',tf=tf,block=block,start_utc=iso(s),last24_start_utc=iso(e-24*STEP[tf]),
                end_exclusive_utc=iso(e),**measure(w))

def previous(original,series):
    for idx,r in enumerate(original,1):
        k=r['instrument'][:-4],r['tf'],r['block']
        s,e=utc(r['start_utc']),utc(r['end_exclusive_utc'])
        base,b=series[k]
        i=(s-base)//STEP[k[1]]
        require(i>=0 and base+i*STEP[k[1]]==s and e-s==96*STEP[k[1]],'old window range')
        row=details(s,e,k,b[i:i+96])
        require(row['direction']==('control' if r['candidate']=='no_trend' else r['candidate']),'address')
        yield dict(id=idx,**row)

def candidates(series,exclude):
    pool=[]
    for k,(t,b) in series.items():
        dt=STEP[k[1]]
        for i in range(96,len(b)+1):
            if not directed(b[i-24:i]): continue
            s,e=t+(i-96)*dt,t+i*dt
            if any(s<right and e>left for left,right in exclude): continue
            m=measure(b[i-96:i])
            if not m['strict_issues']:
                pool.append((e,k,s,m['direction']))
    return sorted(pool)

def pick(pool):
    used=set()
    count=Counter()
    end=0
    out=[]
    for e,k,s,d in pool:
        coin,tf,_=k
        if s<end or (coin,tf,d) in used or count[tf,d]>=3 or count[tf,d,k[2]]>=2: continue
        out.append((e,k,s,d))
        count[tf,d]+=1
        count[tf,d,k[2]]+=1
        used.add((coin,tf,d))
        end=e
    return out

def write(out,name,rows):
    with (out/name).open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def main(source,out):
    series=load(source)
    old,exclude=intervals()
    prev=list(previous(old,series))
    pool=candidates(series,exclude)
    selected=pick(pool)
    print('old retained',[(r['id'],r['direction']) for r in prev if not r['issues']])
    print('old strict',[r['id'] for r in prev if not r['strict_issues']])
    print('candidate windows',len(pool),Counter((k[1],d) for e,k,s,d in pool))
    print('selected',len(selected),Counter((k[1],d) for e,k,s,d in selected))
    require(len(selected)==12,'missing set')
    # Fix the previous exclusion calendar throughout. Remove everything past
    # each decision from all twenty series. Test the entire selection anew.
    rows=[]
    for i,(e,k,s,d) in enumerate(selected,1):
        truncated={key:(t,b[:max(0,(e-t)//STEP[key[1]])]) for key,(t,b) in series.items()}
        require(pick(candidates(truncated,exclude))==selected[:i],'future change')
        source_start,bars=truncated[k]
        window=bars[-96:]
        require(source_start+STEP[k[1]]*len(bars)==e,'time grid')
        row=details(s,e,k,window)
        require(row['direction']==d and not row['strict_issues'],'replay')
        ceiling=2*max(h for h,_,_ in window)
        mirrored=measure([(ceiling-l,ceiling-h,ceiling-c) for h,l,c in window])
        require(not mirrored['strict_issues'] and mirrored['direction']!=d,'mirror')
        require(all(e<=left or s>=right for left,right in exclude),'old overlap')
        require(all(e<=a or s>=b for b,_,a,_ in selected[:i-1]),'overlap')
        rows.append(dict(id=f'V62-{i:02}',**row))
    print('prefix, mirror and overlap checks OK')
    out.mkdir(exist_ok=True,parents=True)
    write(out,'audit30.csv',prev)
    write(out,'picked12.csv',rows)

if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
