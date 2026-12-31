"""Independent Python reimplementation of protected-level counts at e1e908c6.
Read supplied TradingView snapshots locally. Never writes data or makes requests.
"""
import argparse, collections as co, csv, json, math, statistics, sys
from pathlib import Path
from itertools import product

COINS = ('BTC', 'ETH', 'SOL', 'XRP', 'LINK')
TF = {'1m':60, '3m':180, '15m':900, '1h':3600}
BLOCKS = ('older', 'recent')
RULES = ('two','strong','strong3','three','body','twoBodies','now','late','back','retry')
END = ('target','cancel','both')
ENDALL = END+('open',)
BALANCE = ('active','edge','noPierce','noClose','ended','eligible')

def expect(ok, *message):
    if not ok:
        raise ValueError(*message)

def read(root,key,tf):
    b=json.loads((root/(key+'.json')).read_text(encoding='utf-8'))
    fields='tohlcv'
    expect(all(len(b[k])==8000 for k in fields),key,'sizes')
    rows=list(zip(*(b[k] for k in fields)))
    for i,(t,o,h,l,c,v) in enumerate(rows):
        expect(all(type(x) in (int,float) and math.isfinite(x) for x in rows[i]),key,i,'numbers')
        expect(type(t) is int and t%TF[tf]==0 and (i==0 or t-rows[i-1][0]==TF[tf]),key,i,'grid')
        expect(0<l<=min(c,o)<=max(c,o)<=h and v>=0,key,i,'ohlcv')
    return rows

def resample(rows):
    buckets=co.defaultdict(list)
    for row in rows:
        buckets[row[0]//180*180].append(row)
    return [(t,a[0][1],max(x[2] for x in a),min(x[3] for x in a),a[-1][4],sum(x[5] for x in a))
            for t,a in sorted(buckets.items()) if len(a)==3]

def generate(rows,d):
    # d=+1 break up. Normalize such that +x is always the direction of the break.
    t,o,h,l,c,_=map(list,zip(*rows))
    if d<0:
        o,h,l,c=([-q for q in col] for col in (o,l,h,c))
    n=len(rows)
    # Chronological activation by *completion date*, retaining only information
    # known at that time. No scan for the next crossing from a future pivot.
    spikes=[i for i in range(1,n-1) if h[i]>max(h[i-1],h[i+1])]
    troughs={i for i in range(1,n-1) if l[i]<min(l[i-1],l[i+1])}
    spikes_set=set(spikes)
    aa={}
    z=0
    for m in sorted(troughs):
        while z+1<len(spikes) and spikes[z+1]<m:
            z+=1
        if spikes and spikes[z]<m and max(h[spikes[z]+1:m+1])<h[spikes[z]]:
            aa[m]=spikes[z]
    used=set()
    at={}
    for bar in range(5,n):
        f=bar-2
        for p in range(f-2,max(0,f-49),-1):
            if p not in aa or not max(c[f:bar+1])<l[p] or min(c[p+1:f])<l[p]:
                continue
            a=aa[p]
            B=max(h[p+1:f])
            b=h.index(B,p+1,f)
            if B>=h[a] or b not in spikes_set or max(h[b+1:bar+1])>=B:
                continue
            if b not in used:
                used.add(b)
                at[bar]=(p,h[a],B)
            break
    # Level expiry: on the replacement bar, the previous level gets first chance.
    active=None
    pierced=[]
    counter=co.Counter(active=len(at))
    for bar in range(n):
        if active is not None:
            started,p,A,B=active
            if h[bar]>B:
                pierced.append((started,p,A,B,bar,min(l[p:bar])))
                active=None
            elif bar==started+48 or bar in at:
                active=None
                counter['noPierce']+=1
        if bar in at:
            active=(bar,*at[bar])
    if active is not None: counter['edge']+=1
    events=[]
    for started,p,A,B,x,stop in pierced:
        j=next((i for i in range(x,min(n,x+6)) if c[i]>B),None)
        if j is None:
            counter['noClose' if x+6<=n else 'edge']+=1
            continue
        if j+12>=n:
            counter['edge']+=1
            continue
        expect(p<started<x<=j and stop<B<A,'levels')
        if any(h[i]>=A or l[i]<=stop for i in range(x,j+1)):
            counter['ended']+=1
            continue
        counter['eligible']+=1
        target=next((i-j for i in range(j+1,j+13) if h[i]>=A),13)
        cancel=next((i-j for i in range(j+1,j+13) if l[i]<=stop),13)
        end=min(target,cancel)
        terminal='open' if end==13 else 'both' if target==cancel else 'target' if target<cancel else 'cancel'
        hits={}
        if c[j+1]>B:
            hits['two']=1
            if j>=20:
                cut=statistics.median(abs(o[i]-c[i]) for i in range(j-20,j))*1.5
                if cut>0 and all(c[i]>o[i] and c[i]-o[i]>=cut for i in (j,j+1)):
                    hits['strong']=1
            if c[j+2]>B:
                hits['three']=2
                if 'strong' in hits: hits['strong3']=2
            else:
                hits['back']=2
                for i in range(j+3,j+6):
                    if c[i]>B:
                        hits['retry']=i-j
                        break
        ids=[i for i in range(x,j+6) if c[i]!=o[i] and max(c[i],o[i])>B]
        if len(ids)>1 and ids[1]>j:
            hits['twoBodies']=ids[1]-j
        if len(ids)>2 and ids[2]>j:
            dt=ids[2]-j
            hits['body']=dt
            hits['late' if ids[2]-x>2 else 'now']=dt
            # Reclassify independently of the delay between initial wick and first body.
            hits['spaced' if ids[2]-ids[0]>2 else 'consecutive']=dt
            if ids[2]-x>2 and ids[2]-ids[0]==2:
                hits['initialDelay']=dt
            gap1=ids[1]>ids[0]+1
            gap2=ids[2]>ids[1]+1
            if gap1 or gap2: hits['gapBoth' if gap1 and gap2 else 'gap12' if gap1 else 'gap23']=dt
            if c[ids[2]]<=B:
                hits['thirdReturned']=dt
            if max(c[j],o[j])>B and c[j+1]>B and c[j+2]<=B:
                hits['twoAndBack']=dt
        if len(ids)>1 and ids[1]<=j: hits['preC1two']=ids[1]-j
        if len(ids)>2 and ids[2]<=j: hits['preC1three']=ids[2]-j
        if j>=14:
            tr=sum(max(h[i],c[i-1] if i else h[i])-min(l[i],c[i-1] if i else l[i]) for i in range(j-14,j))
        else: tr=0
        dist=14*(A-c[j+1])/tr if tr>0 else math.nan
        events.append(dict(j=j,ts=t[j],dir=d,stop=stop,A=A,B=B,x=x,ids=tuple(ids[:3]),end=end,
                           term=terminal,held=c[j+12]>B,dist=dist,hits=hits))
    return counter,events

def score(es,key):
    hits=[e for e in es if key in e['hits']]
    lag=co.Counter(e['term'] for e in hits if e['end']<=e['hits'][key])
    live=[e for e in hits if e['end']>e['hits'][key]]
    count=co.Counter(e['term'] for e in live)
    return [len(es),key,len(hits),*[lag[z] for z in END],len(live),*[count[z] for z in ENDALL],
            sum(e['held'] for e in live),sum(e['term']=='target' for e in es)-count['target']]

def pairs(es,key):
    live=[e for e in es if key in e['hits'] and e['end']>1]
    ends=co.Counter(e['term'] for e in live if e['end']==2)
    ret=[e for e in live if e['end']>2 and 'back' in e['hits']]
    ok=[e for e in live if e['end']>2 and 'three' in e['hits']]
    return [key,len(live),*[ends[z] for z in END],len(ok),len(ret),sum(e['term']=='target' for e in ret),sum(e['term']=='target' for e in ok)]

def verify(path,rows,partial=False,nkey=0):
    with path.open(encoding='utf8') as f:
        expected=list(csv.reader(f))[1:]
    if partial:
        keys={tuple(map(str,row[:nkey])) for row in rows}
        expected=[x for x in expected if tuple(x[:nkey]) in keys]
    expect(len(expected)==len(rows),path,len(expected),len(rows))
    for i,(old,new) in enumerate(zip(expected,rows)):
        expect(old==list(map(str,new)),path,i+2,old,new)
    print('OK',path.name,len(rows))


def compare_events(root,ref,actual,subset='all'):
    """Compare every JS event with a separately generated Python record."""
    import hashlib,subprocess
    src=ref/'check.cjs'
    expect(hashlib.sha256(src.read_bytes()).hexdigest()=='86d4044acf438b978f9d5a109a540af969e006f81554436804b30a6eb8002a15',src,'unexpected version')
    exe=r'''
const fs=require("node:fs"),path=require('node:path');
const [src,root,subset]=process.argv.slice(1)
const sources=fs.readFileSync(src,'utf8').split('const fs=require(')[0]
const {protectedTest,three}=new Function(sources+';return {protectedTest,three}')()
const events=[]
for(const coin of ['BTC','ETH','SOL','XRP','LINK'])for(const tf of ['1m','3m','15m','1h'])for(const q of ['older','recent']){
 if(subset==='partial'&&q==='older'&&(tf!=='15m'||!['BTC','LINK','XRP'].includes(coin)))continue
 if(!['partial','all'].includes(subset)&&q!==subset)continue
 const raw=JSON.parse(fs.readFileSync(path.join(root,(q==='older'?'older':'')+coin+(tf==='3m'?'1m':tf)+'.json'),'utf8'))
 events.push(...protectedTest(tf==='3m'?three(raw):raw,coin,tf,q).events)
}
console.log(JSON.stringify(events))
'''
    run=subprocess.run(['node','-e',exe,str(src),str(root),subset],capture_output=True,text=True,check=True)
    js=json.loads(run.stdout)
    def signature(a):
        return a['coin'],a['tf'],a['block'],a['t'],a['direction'],a['terminal'],a['when'],a['held'],a['warm'],a['distance'],tuple(sorted(a['hits'].items()))
    js_counts=co.Counter(signature(e) for e in js)
    py_counts=co.Counter((e['coin'],e['tf'],e['block'],e['ts'],e['dir'],e['term'],e['end'],e['held'],e['j']>=20,
                          None if math.isnan(e['dist']) else e['dist'],tuple(sorted((k,v) for k,v in e['hits'].items() if k in RULES)))
                         for e in actual)
    expect(js_counts==py_counts,'different events',list((js_counts-py_counts).keys())[:2],list((py_counts-js_counts).keys())[:2])
    print('Identical JS/Python events',len(js))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('input',type=Path)
    ap.add_argument('--partial',action='store_true')
    ap.add_argument('reference',type=Path)
    args=ap.parse_args()
    snaps={}
    for coin,tf,block in product(COINS,('1m','15m','1h'),BLOCKS):
        k=('older' if block=='older' else '')+coin+tf
        if args.partial and block=='older' and (coin not in ('BTC','LINK','XRP') or tf!='15m'):continue
        data=read(args.input,k,tf)
        if block=='recent' and (coin,tf,'older') in snaps:
            expect(data[0][0]-snaps[(coin,tf,'older')][-1][0]==TF[tf],k,'join')
        snaps[coin,tf,block]=data
        if tf=='1m':snaps[coin,'3m',block]=resample(data)
    balances=[]
    all_events=[]
    for coin,tf,block in product(COINS,TF,BLOCKS):
        if (coin,tf,block) not in snaps:continue
        rows=snaps[coin,tf,block]
        total=co.Counter()
        for d in [1,-1]:
            bal,events=generate(rows,d)
            for e in events:
                e.update(coin=coin, tf=tf, block=block)
            total.update(bal)
            all_events.extend(events)
        balances.append([coin,tf,block,*[total[k] for k in BALANCE]])
    groups={'all':all_events}
    groups.update({val:[e for e in all_events if e[k]==val] for k,vs in [('block',BLOCKS),('coin',COINS),('tf',TF)] for val in vs})
    groups['short']=[e for e in all_events if e['j']<20]
    groups['near']=[e for e in all_events if 0<e['dist']<=1]
    groups['far']=[e for e in all_events if e['dist']>1]
    compare_events(args.input,args.reference,all_events,'partial' if args.partial else 'all')
    if args.partial:
        print('18 inputs. Published aggregate reference rows checked for complete recent only.')
        groups={'recent':groups['recent']}
    verify(args.reference/'balance.csv',balances,args.partial,3)
    verify(args.reference/'protected.csv',[[label]+score(es,key) for label,es in groups.items() for key in RULES],args.partial,1)
    verify(args.reference/'paired.csv',[[label]+pairs(es,key) for label,es in groups.items() for key in ['two','strong']],args.partial,1)
    for key in ('now','late','spaced','initialDelay','consecutive','gap12','gap23','gapBoth','twoAndBack','thirdReturned','preC1two','preC1three'):
        print(*score(all_events,key))
    print('first_two_closes_then_gap_and_third_body',*score([e for e in all_events if 'two' in e['hits'] and e['ids'][:2]==(e['j'],e['j']+1)],'gap23'))
    for key in ('initialDelay','spaced','twoAndBack','thirdReturned','preC1two','preC1three'):
        examples=[e for e in all_events if key in e['hits'] and e['hits'][key]<e['end']]
        if examples:
            e=examples[0]
            print('example',key,e['coin'],e['tf'],e['block'],e['ts'],e['dir'],'pierce',e['x'],'C1',e['j'],'body',*e['ids'])
    # Loss of timely goals vs false alarms removed, counted on a common cohort
    for key in ['twoBodies','two','strong','strong3','three','body','retry']:
        row=score(all_events,key)
        print('score',key,'targets',row[7],'cancel',row[8],'net',row[7]-row[8],'eligible',row[0])
if __name__=='__main__':main()
