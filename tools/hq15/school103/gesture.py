"""Read-only local check of the 65 available frames around SRT 1644–1647."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent
def check(ok, label):
    if not ok:
        raise ValueError(label)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def table(path, expected):
    data = (HERE / path).read_bytes().replace(b'\r\n', b'\n')
    check(digest(data) == expected, path)
    return list(csv.reader(io.StringIO(data.decode('utf8')), delimiter='\t'))[1:]

def measure(data, expected):
    check(digest(data) == expected, 'PNG')
    with Image.open(io.BytesIO(data)) as im:
        check(im.format == 'PNG' and im.size == (2560,1376), 'format')
        rgb = np.asarray(im.crop((630,350,1000,860)).convert('RGB'), dtype=np.int16)
    r,g,b = rgb.transpose(2,0,1)
    values = []
    for offset in (0,-8,8):
        red = (r-g > 46+offset) & (r-b > 33+offset) & (g < 100-offset)
        green = (g-r > 35+offset) & (b-r > 25+offset) & (g < 172-offset)
        rects = [(red,635,357,683,689),(red,630,770,940,851),
                 (red,928,378,961,450),(red,740,665,850,770),
                 (green,640,378,680,404),(green,768,718,815,751)]
        values.append(tuple(int(m[y-350:v-350,x-630:u-630].sum()) for m,x,y,u,v in rects))
    return values

def state(v):
    first,base,conf,hl,hhlabel,hllabel = v
    check(min(hhlabel,hllabel)>60, 'green')
    return (first>250,base>140,conf>80,hl>120)

def validate(rows):
    check(len(rows)==65 and len(set(x[0] for x in rows))==65, 'inventory')
    check(all(a[0]<b[0] and a[1]<b[1] for a,b in zip(rows,rows[1:])), 'time')
    for k,t,n,values in rows:
        check(len(values)==3, 'variants')
        for v in values:
            check(state(v)==(k>=295500,k>=295561,k>=295705,295750<=k<=295813),'regions')
    edges=[(a[0],b[0],b[1]-a[1],a[2],b[2]) for a,b in zip(rows,rows[1:])
           if state(a[3][0])!=state(b[3][0])]
    check(edges==[(295436,295500,1067,'1644','1645'),(295500,295561,1017,'1645','1645'),
                  (295678,295705,450,'1646','-'),(295727,295750,384,'1647','1647'),
                  (295813,295854,683,'1647','1647')], 'edges')
    check(max(b[1]-a[1] for a,b in zip(rows,rows[1:]))==1067,'gap')
    return edges

def main(path):
    cues = table('text-cues.tsv','0bc03753fc006d18fa2fdbc3747b428ccfc1ea99d34083168734745060caafc6')
    frames = table('../school81/frames.tsv','bf686e063a958f0addd702490e731e05fa3d0eb438a2e7520bf0626053131763')
    lo,hi = int(cues[1643][1]), int(cues[1647][1])
    lookup = [(int(i),int(t),n) for i,t,side,n in frames if lo<=int(t)<hi]
    rows=[]
    with ZipFile(path) as z:
        raw=z.read('index.json')
        check(digest(raw)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index')
        idx=json.loads(raw)
        source=sorted((int(i),t) for i,t in idx['selected'].items() if lo<=t<hi)
        check(source==[(k,t) for k,t,n in lookup], 'selection')
        for k,t,n in lookup:
            tags=[c[0] for c in cues if int(c[1])<=t<int(c[2])]
            check(tags==([] if n=='-' else [n]), 'SRT')
            name=f'frames/f{k:08d}.png'
            check(z.namelist().count(name)==1, 'copy')
            rows.append((k,t,n,measure(z.read(name),idx['frame_hashes'][str(k)])))
    edges=validate(rows)
    def reject(label,fn):
        try:
            fn()
        except ValueError as e:
            check(str(e)==label,'wrong rejection '+str(e))
            return
        raise RuntimeError('missed '+label)
    reject('PNG',lambda:measure(b'changed',''))
    reject('inventory',lambda:validate(rows[:-1]))
    reject('time',lambda:validate(rows[:2]+[rows[3],rows[2]]+rows[4:]))
    for k,idx,v in [(295705,2,0),(295727,3,300),(295750,3,0),(295854,3,300),
                    (295786,5,0),(295436,0,400),(295561,1,0)]:
        temp=list(rows)
        j=next(i for i,x in enumerate(rows) if x[0]==k)
        a,t,n,vals=rows[j]
        mod=list(vals[2])
        mod[idx]=v
        temp[j]=a,t,n,[*vals[:2],mod]
        reject('green' if idx==5 else 'regions',lambda:validate(temp))
    for k in [295705,295750,295854]:
        temp=[(i,t,'1648' if k==i else n,v) for i,t,n,v in rows]
        reject('edges',lambda:validate(temp))
    print('кадр\tмс\tSRT\tот_HH\tниз_линии\tу_CONF\tвокруг_HL\tзелёный_HH\tзелёный_HL')
    for k,t,n,v in rows:
        print(k,t,n,*v[0],sep='\t')
    print('65 frames, 3 masks, 13 controls, edges',edges,file=sys.stderr)
if __name__=='__main__':
    main(sys.argv[1])
