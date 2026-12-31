"""Targeted read-only check of two views of one March demonstration."""
import sys, io, json, hashlib, csv
from zipfile import ZipFile
from PIL import Image
import numpy as np

def require(x, name):
    if not x:
        raise ValueError(name)

def sha(x):
    return hashlib.sha256(x).hexdigest()

def measure(a, cut, line):
    result=[]
    for x in (1161,1172,1184,1196,1208):
        ys=np.flatnonzero((a[355:625,x-3:x+4]<cut).all(axis=1))+355
        # The horizontal CONF covers even the gaps between the bodies.
        require(bool((a[465,x-3:x+4]<130).all())==line,'level')
        ys=ys[ys!=465]
        require(len(ys)==2,'outline')
        up,down=map(int,ys)
        require(down-up>=10,'span')
        inside=a[up+3:down-2,x-2:x+3]
        light=int(np.median(inside)>190)
        require((140<=np.median(inside)<=168) or (214<=np.median(inside)<=235),'fill')
        h,l=up,down
        while h>355 and a[h-1,x]<cut:
            h-=1
        while l<624 and a[l+1,x]<cut:
            l+=1
        for first,last in [(h,up),(down+1,l+1)]:
            for y in range(first,last):
                # At the cursor row on 274288 the left neighbour is a dot.
                if line and y==567 and x in (1184,1196):
                    require(a[y,x-1]<15 and a[y,x+1]>210 and 50<a[y,x]<90,'cursor')
                else:
                    require(min(a[y,x-1],a[y,x+1])>210,'width')
        for y in (h-1,l+1):
            require((a[y,x-1:x+2]>210).all(),'end')
        require(355<h<=up<down<=l<624,'bounds')
        result.append([x,h,up,down,l,light])
    return result

def main(p0,pe):
    with ZipFile(p0) as z, ZipFile(pe) as e:
        raw=z.read('index.json')
        require(sha(raw)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','00')
        dig=json.loads(raw)['frame_hashes']
        idx=e.read('index.json')
        require(sha(idx)=='671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910','E')
        require(json.loads(idx)['selected_ms']['274526']==4575433,'time')
        w=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
        w.writerow('кадр x максимум верх низ минимум светлая'.split())
        base=None
        count=0
        for k,src in [(274288,z),(274526,e)]:
            data=src.read(f'frames/f{k:08d}.png')
            require(sha(data)==dig[str(k)],'image')
            with Image.open(io.BytesIO(data)) as im:
                require(im.size==(2560,1376) and im.format=='PNG','format')
                a=np.asarray(im.convert('L'))
            for cut in (125,115,135):
                r=measure(a,cut,k==274288)
                if base is None:
                    base=r
                require(r==base,'view')
            for row in r:
                w.writerow([k]+row)
                x,h,u,d,l,_=row
                for y,v in [(h-1,60),(l+1,60),(u,237),(d,237)]:
                    b=a.copy()
                    b[y,x]=v
                    try:
                        changed=measure(b,125,k==274288)!=base
                    except ValueError:
                        changed=True
                    require(changed,'negative')
                    count+=1
        print(f'2 frames, 1 scene, 3 cutoffs, {count} changes detected',file=sys.stderr)

if __name__=='__main__':
    main(*sys.argv[1:])
