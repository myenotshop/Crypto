"""Instructor-only audit of replay order. Never loads student keys, sends or prints media."""
import sys, io, json
from collections import defaultdict
from bisect import bisect_right
from zipfile import ZipFile
import numpy as np
from PIL import Image
from one_view import BEFORE, one_view, reviewer_view
from source_clock import ROOT, require, sha, tsv, srt

SOURCE='03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea'
LATER={270735:270811,290007:290045,290072:290073,365094:365153,365845:365866,365953:366023}
PROBES={
    1491:([1348,1359,1371],[256,256,315]),
    1609:([1303,1318,1334,1349,1365,1380],[840,759,658,643,670,605]),
    2046:([1221,1233,1244,1256,1268,1279,1291,1302],[580,635,665,697,735,733,658,648])}
KNOWN={1491:['СТ.','СТ.','СТТ'],
       1609:['ТССТ..']*2+['ТССТТ.']*2+['ТССТТС']*2,
       2046:['ТСТ.....','ТСТС....'],
       2050:['ТСТСТС..']*2+['ТСТСТСТ.'],
       2051:['ТСТСТСТ.']+['ТСТСТСТС']*3}

def fixed(data,digest):
    require(sha(data)==digest,'digest')
    return json.loads(data)

def records(z,e):
    for archive in (z,e):
        require(len(archive.namelist())==len(set(archive.namelist())),'ambiguous name')
    idx=fixed(z.read('index.json'),'bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca')
    extra=fixed(e.read('index.json'),'671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910')
    base=ROOT/'../../../учебная-база/видео-разборы/v2'
    meta=fixed((base/(SOURCE+'.json')).read_bytes(),'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')
    require(all(meta[k]==idx[k] for k in ('video','captions')),'receipt')
    raw=(ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw+b'\n')==meta['captions'],'captions')
    cues=srt(raw)
    require(len(cues)==2324 and all(a[2]<=b[1] for a,b in zip(cues,cues[1:])),'time order')
    starts=[row[1] for row in cues]
    def interval(t):
        k=bisect_right(starts,t)
        return k if k and t<cues[k-1][2] else 0
    for i,a,b,_ in cues:
        require(interval(a)==interval(b-1)==i and interval(b)!=i,'edges')
    logs=[]
    for side,digest in [('A','f1e6e55957a050e149108d7514d3accccd1c1f18723a558a3517db1d04432031'),
                        ('B','24b0b51e821345e7a8146b591d15f13c942c7881ee58f4425c0c25a4d01fc338')]:
        source=fixed(e.read('notes/'+side+'.json'),digest)
        log={x['label']:x['images'] for x in source}
        require(len(log)==len(source) and all(x['side']==side for x in source),'logs')
        logs.append(log)
    parts=[]
    for h in meta['chunks']:
        parts.extend(fixed((base/'parts'/SOURCE/(h+'.json')).read_bytes(),h))
    saved={}
    for source,name in [(idx['selected'],'0'),(extra['selected_ms'],'E')]:
        for k,t in source.items():
            n=int(k)
            require(n not in saved or saved[n][0]==t,'shared')
            saved[n]=(t,saved.get(n,(None,''))[1]+name)
    require(len(saved)==579,'PNG count')
    stamps={int(n):(int(t),origin,c) for n,t,origin,c in tsv('../school81/frames.tsv')}
    require({n:(t,o,str(interval(t) or '-')) for n,(t,o) in saved.items()}==stamps,'PNG map')
    shown=[]; by_cue=defaultdict(list); address={}; zoom={}; times={}
    for j,v in enumerate(parts):
        A,B=v['Codex'],v['Claude Code']
        require(A['shown']==B['shown'],'two orders')
        ids=[n for n,_ in A['shown']]
        for side,log in zip((A,B),logs):
            require(log['part-'+str(j)]==ids and log.get('zoom-'+str(j),[])==side['zoom'],'actual order')
        for pos,(n,t) in enumerate(A['shown']):
            require(n not in times and (n not in saved or t==saved[n][0]),'stamp')
            times[n]=t
            address[n]=(j+1,pos//4+1,pos%4+1)
            by_cue[interval(t)].append(n)
            zoom[n]=('A' if n in A['zoom'] else '')+('B' if n in B['zoom'] else '')
        shown.append(ids)
    for side in 'AB':
        used=[(p[-1],max(ids)) for p in shown if (ids:=[n for n in p if side in zoom[n]])]
        print('zoom',side,len(used),'earlier than end',sum(a>b for a,b in used),file=sys.stderr)
    require(meta['mode']=='study','study mode')
    require(len(parts)==378 and list(times)==sorted(map(int,idx['frame_hashes'])) and len(times)==16673,'order')
    require(all(a<b for a,b in zip(times.values(),list(times.values())[1:])),'timestamps')
    require([(n,t) for n,t in times.items() if round(n*1000/60)!=t]==[(411613,6860233)],'clock exception')
    require(interval(6860233)==interval(6860217)==0,'end')
    return cues,by_cue,shown,address,times,zoom,saved,idx['frame_hashes']

def sheets(shown,size):
    return [ns[j:j+size] for ns in shown for j in range(0,len(ns),size)]

def audit(cues,groups,shown,saved):
    assigned={n:c for c,ns in groups.items() for n in ns}
    require(len(assigned)==16673,'coverage')
    stats={};rows={}
    for width in (1,2,4,8):
        pages=sheets(shown,width)
        require([n for p in pages for n in p]==sorted(assigned),'order of pages')
        future=defaultdict(list);same=defaultdict(list);both=defaultdict(list)
        for p in pages:
            for j,n in enumerate(p[:-1]):
                c=assigned[n]
                if c:
                    future[c].append(n)
                    if assigned[p[j+1]]==c:
                        same[c].append(n)
                    if n in saved and any(m in saved and assigned[m]==c for m in p[j+1:]):
                        both[c].append(n)
        stats[width]=[len(pages),sum(len(p)<width for p in pages),
                      *[v for m in (future,same,both) for v in (len(m),sum(map(len,m.values())))]]
        if width==4:
            for i,a,b,_ in cues:
                ids=groups.get(i,[])
                rows[i]=[a,b,len(ids),sum(n in saved for n in ids),len(future[i]),len(same[i]),len(both[i])]
    require(stats[4]==[4261,186,2185,10546,1650,8812,65,131],'sheet regression')
    require(stats[1]==[16673,0,0,0,0,0,0,0] and stats[4][1]==186,'sheet boundaries')
    require(sheets([[2,4,6,8,9],[11,13]],4)==[[2,4,6,8],[9],[11,13]],'tail')
    require(sum(v[2] for v in rows.values())+len(groups[0])==16673 and
            sum(v[3] for v in rows.values())==540,'total')
    print('sheet size / pages / partial / cue and earlier address counts with later neighbour, same cue, both PNG within cue',file=sys.stderr)
    for k,v in stats.items():print(k,*v,file=sys.stderr)
    for col in (2,3):
        print('0,1,>=2',*[sum(min(v[col],2)==j for v in rows.values()) for j in range(3)],file=sys.stderr)
    print('outside',len(groups[0]),sum(n in saved for n in groups[0]),file=sys.stderr)
    # Independent count: inspect later cells in reverse order, resetting at each page.
    check={i:[0]*5 for i,_,_,_ in cues}
    for ids in shown:
        future_cues=set(); available=set()
        for j in reversed(range(len(ids))):
            if j==len(ids)-1 or j%4==3:
                future_cues.clear()
                available.clear()
            n=ids[j]
            c=assigned[n]
            if c:
                v=check[c]
                v[0]+=1
                v[1]+=n in saved
                v[2]+=bool(future_cues)
                v[3]+=c in future_cues
                v[4]+=n in saved and c in available
            future_cues.add(c)
            if n in saved:available.add(c)
    require(check=={i:v[2:] for i,v in rows.items()},'reverse')
    return rows

def pattern(raw,c):
    g=np.asarray(Image.frombytes('RGB',(2560,1376),raw).convert('L'))
    xs,ys=PROBES[c if c<2000 else 2046]
    result=''
    for x,y in zip(xs,ys):
        val=np.median(g[y-1:y+2,x-2:x+3])
        char='Т' if 145<=val<=165 else 'С' if 215<=val<=230 else '.' if 231<=val<=242 else None
        require(char is not None,'unknown state')
        result+=char
    return result

def checks(z,e,groups,address,times,zoom,saved,hashes):
    def fetch(n):
        k='frames/f%08d.png'%n
        data=(z if '0' in saved[n][1] else e).read(k)
        if saved[n][1]=='0E':require(data==e.read(k),'two packs')
        require(sha(data)==hashes[str(n)],'PNG hash')
        return data
    out={}; rejected=0
    for c,states in KNOWN.items():
        ids=[n for n in groups[c] if n in saved]
        require(len(ids)==len(states),'scope')
        for n,state in zip(ids,states):
            with Image.open(io.BytesIO(fetch(n))) as im:
                pixels=im.convert('RGB').tobytes()
            require(pattern(pixels,c)==state,'observed '+str(n))
            out[n]=[c,n,times[n],*address[n],zoom[n] or '-',state]
    require(set(BEFORE)==set(LATER)|{232457,274026},'scope')
    for n,m in LATER.items():
        c=out[n][0]
        require(c==out[m][0] and out[n][-1]!=out[m][-1] and n<m,'change')
        calls=[]
        def spy(i):
            calls.append(i)
            return fetch(i)
        view=reviewer_view(c,n,spy)
        result=view(n)
        require(calls==[n] and len(result)==2560*1376*3 and pattern(result,c)==out[n][-1],'single view')
        for args in [(c,n,m),(c,n,None),(c,None,n),(c+1,n,n),(c,n,[n,m]),
                     (c,n,True),(c,float(n),n),(c,n,str(n)),(c,n,n-1),(c,n+1,n+1)]:
            calls.clear()
            try:one_view(*args,spy)
            except ValueError:
                require(not calls,'read before validation')
                rejected+=1
            else:raise ValueError('leak')
        for bad in (fetch(m),fetch(n)+fetch(m),fetch(n)[:-1]):
            try:one_view(c,n,n,lambda _:bad)
            except ValueError:rejected+=1
            else:raise ValueError('bytes')
    calls.clear()
    try:reviewer_view(1609,290007,spy)(290072)
    except ValueError:require(not calls,'rebound');rejected+=1
    else:raise ValueError('later allowed marker')
    require(rejected==79,'negative controls')
    require(zoom[290072]=='B' and zoom[290073]=='A','different zoom in part 275')
    print('different before/after, same sheet',sum(address[n][:2]==address[m][:2] for n,m in LATER.items()),file=sys.stderr)
    print('accepted',len(LATER),'rejected',rejected,file=sys.stderr)
    return out

def main(pack,extra,*flags):
    with ZipFile(pack) as z, ZipFile(extra) as e:
        cues,groups,shown,address,times,zoom,saved,hashes=records(z,e)
        report=audit(cues,groups,shown,saved)
        cases=checks(z,e,groups,address,times,zoom,saved,hashes)
    if not flags:
        print('№','с_мс','до_мс','адреса','PNG','раньше_соседа','внутри_фразы','оба_PNG_внутри',sep='\t')
        for i,row in report.items():print(i,*row,sep='\t')
    else:
        require(flags==('--cases',),'usage')
        print('№','кадр','мс','часть','лист_4','ячейка','увеличено','состояние',sep='\t')
        for row in cases.values():print(*row,sep='\t')
if __name__=='__main__':main(*sys.argv[1:])
