"""Check drawn horizontal body edges on the pinned 284689. Read only."""
import io, sys, csv, json, hashlib
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image

def check(v,name):
    if not v:
        raise ValueError(name)

def locate(a,threshold):
    d=(a[:,:,:2]<threshold).all(axis=2)
    out=[]
    for x in range(760,1290):
        rows=d[280:1100,x-5:x+6].all(axis=1)&~(d[280:1100,x-6]&d[280:1100,x+6])
        ys=np.flatnonzero(rows)+280
        if len(ys)==2:
            band=d[ys[0]:ys[1]+1]
            if band[:,x-5].all() and band[:,x+5].all():
                out.append([x,int(ys[0]),int(ys[1]),'два края'])
        if len(ys)==1:
            y=int(ys[0])
            if all(d[y+j,x] and not d[y+j,x-1] and not d[y+j,x+1] for j in (-3,-2,-1,1,2,3)):
                out.append([x,y,y,'одна черта'])
    return out

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main(pack,evidence):
    with ZipFile(pack) as p, ZipFile(evidence) as e:
        idx=p.read('index.json')
        check(digest(idx)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','manifest')
        png=e.read('frames/f00284689.png')
        check(digest(png)==json.loads(idx)['frame_hashes']['284689'],'frame')
        with Image.open(io.BytesIO(png)) as im:
            check(im.size==(2560,1376) and im.format=='PNG','format')
            a=np.asarray(im.convert('RGB'))
    base=locate(a,125)
    expected=[int(l.split('\t')[1]) for l in Path(__file__).with_name('span.tsv').read_text('utf8').splitlines()[1:]]
    check(len(base)==34 and [r[0] for r in base]==expected,'axis')
    check([i+1 for i,r in enumerate(base) if r[1]==r[2]]==[16,19,20],'single')
    check(max(r[2] for r in base)==797,'lowest body')
    check(base==locate(a,138),'threshold')
    low=locate(a,110)
    print('cut 110',len(low),'missing',sorted(set(expected)-{r[0] for r in low}),'extra',sorted({r[0] for r in low}-set(expected)),file=sys.stderr)
    n=0
    for x,u,l,_ in base:
        b=a.copy()
        b[l,x]=237
        check(locate(b,125)!=base,'lost edge')
        b=a.copy()
        b[906:922,x-5:x+6]=96
        b[907:921,x-4:x+5]=154
        check(locate(b,125)!=base,'extra body')
        n+=2
    w=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    w.writerow(['ось','x','верх','низ','вид'])
    for i,r in enumerate(base,1):
        w.writerow([i]+r)
    print('cuts 125 and 138 agree, changes detected',n,file=sys.stderr)

if __name__=='__main__':
    main(*sys.argv[1:])
