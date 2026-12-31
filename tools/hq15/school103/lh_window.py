"""Fixed instructor example. No API calls, student answers, or automatic grading."""
import argparse,io
from zipfile import ZipFile
from PIL import Image
import numpy as np
from source_clock import ROOT,require,sha
from cut_check import records
from clip_check import master

# Registration by the 13 May candle, independently of the number visible after it.
X={818:1336,735:1281,810:1281,779:1294,703:1318,671:1337,652:1337,683:1332,802:1331}
def segments(mask,offset):
    v=np.flatnonzero(mask)+offset
    return [(int(g[0]),int(g[-1])) for g in np.split(v,np.where(np.diff(v)>1)[0]+1) if len(g)>1]

def bodies(p):
    marks=np.flatnonzero((p[550:890,1149:1249]<205).sum(axis=1)>92)+550
    require(len(marks)==1,'level')
    level=int(marks[0])
    x=X[level]
    bars=[]
    for k in range(5):
        j=x+11*k
        region=p[level-155:level+180,j-4:j+5]
        spans=segments((region[:,0]<132)&(region[:,8]<132),level-155)
        good=[]
        for a,b in spans:
            if b-a<2:continue
            inner=p[a+1:b,j-3:j+4]
            ratio=np.mean((inner>135)&(inner<178)) if k>=2 else np.mean((inner>194)&(inner<235))
            if ratio>.52:good.append((a,b))
        require(len(good)<=1,'ambiguous body')
        if not good:
            require(k>0 and not np.any(((region>135)&(region<178)).sum(1)>=6),'missing body')
            continue
        require(k==len(bars),'hole')
        bars+=good
    require(bars[0][1]<level and sum(p[level+4:level+31,x]<135)>=20,'wick 13')
    require(len(bars) in (1,4,5),'unexpected phase')
    if len(bars)>1:
        require(bars[1][1]<level and bars[2][0]<level<bars[2][1],'crossing')
        require(all(a[1]==b[0] for a,b in zip(bars[2:],bars[3:])),'adjacent')
    return x,level,bars

def peaks(p,x,end,lo,threshold):
    highs={}
    roofs={}
    for i in range(-5,end+1): # -5 means 25 April, 0 is 30 April
        j=x+11*(i-13)-int(x==1281 and i<3)
        z=p[lo:925,j-4:j+5]<threshold
        sides=segments(z[:,0]&z[:,8],lo)
        roof=next(a for a,b in sides if b-a>=2)
        roofs[i]=roof
        u=segments(z[:,4],lo)
        highs[i]=next(a for a,b in u if a<=roof<=b+1)
    return highs,roofs

def check_pair(h,r,end):
    require(sorted(h)==sorted(r)==list(range(-5,end+1)),'extent')
    tips=[i for i in range(-4,end) if h[i]<min(h[i-1],h[i+1])]
    require(tips==[-2,1,3,8,10,12]+([14] if end>14 else []),'peaks')
    require(sorted(h,key=h.get)[:2]==[10,8] and h[8]-h[10] in (1,2,3),'nearest highs')
    require([i for i in r if r[i]==min(r.values())]==[8,9],'roofs')
    return tips

def check_order(order):
    require(len(order)==49 and list(order)==sorted(order),'window')
    require([v for v in order.values()]==[0]*3+[2]*17+[3]*29,'order')
    require([(k,order[k]) for k in [294380,294509,294693,294800]]==
            [(294380,0),(294509,2),(294693,2),(294800,3)],'bounds')

def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError('mutation accepted')

def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('source')
    arg.add_argument('evidence')
    arg.add_argument('--tables',action='store_true')
    args=arg.parse_args()
    rows=['frame\tms\tcue\tpart\tpage\tslot\tx13\tlevel_y\tmay13_roof_y\tmay14_roof_y\tmay15_floor_y\tmay16_floor_y\tmay17_floor_y\tcount\ty08_y09_y10\troofs08_09_10\tlast_peak_may']
    order={}
    with ZipFile(args.source) as z, ZipFile(args.evidence) as e:
        cues,by,_,ad,t,_,saved,hashes=records(z,e)
        require(sha(master(z)[4888000*32:4987000*32])=='3800e23be509df8951be5d55c58f7daa7978211a7683de40cf9533fb4a231a04','audio')
        for k,w in [(1636,'фейковий'),(1638,'двох'),(1640,'трет'),(1643,'lower high'),(1651,'найвищій'),(1663,'Якщо')]:
            require(w in ' '.join(cues[k-1][3]),'cue')
        seq=[n for n in t if 294213<=n<=295288]
        require(seq[-1]==by[1643][-1] and t[294509]-t[294380]==2150 and t[294800]-t[294693]==1783,'times')
        require(ad[294380]==(281,4,3) and ad[294509]==(281,4,4),'same page')
        stages={294213:385,294380:315,294509:315,294591:180,294898:375}
        for n in seq:
            require('0' in saved[n][1] and ad[n][0]==281+int(n>=294900),'source')
            raw=z.read('frames/f%08d.png'%n)
            require(sha(raw)==hashes[str(n)],'bytes')
            p=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'))[:,:,0]
            x,l,b=bodies(p)
            days=12+len(b)
            order[n]=sum(y>l for _,y in b)
            top=roofs=last='-'
            if n in stages:
                h,r=peaks(p,x,days,stages[n],125)
                for threshold in (115,135):
                    u,v=peaks(p,x,days,stages[n],threshold)
                    require(h==u and v==(r|{13:662} if (n,threshold)==(294380,115) else r),'contrast')
                    check_pair(u,v,days)
                last=check_pair(h,r,days)[-1]
                top,roofs=(','.join(str(a[i]) for i in (8,9,10)) for a in (h,r))
                reject(check_pair,h|{8:h[10]},r,days)
                reject(check_pair,h|{8:h[10]-1},r,days)
                reject(check_pair,h,r|{9:r[9]+1},days)
                reject(check_pair,h,r,days-1)
            cue=next(i for i in [0,*range(1635,1644)] if n in by[i])
            edges=[a if j<2 else d for j,(a,d) in enumerate(b)]
            rows.append('\t'.join(map(str,[n,t[n],cue or '-',*ad[n],x,l,*edges,*(['-']*(5-len(b))),order[n],top,roofs,last])))
        check_order(order)
        for n,k in [(294380,1),(294509,1),(294693,3),(294800,2)]:reject(check_order,order|{n:k})
        reject(check_order,dict(list(order.items())[1:]))
    data=('\n'.join(rows)+'\n').encode()
    path=ROOT/'lh-window.tsv'
    if args.tables:path.write_bytes(data)
    require(path.read_bytes()==data,'TSV')
    print(len(order),'frames, 5 peak comparisons, 25 mutations rejected')

if __name__=='__main__':main()
