"""L1 teacher-only scene. Inputs remain local. Tabular measurements to stdout."""
import csv
import io
import json
import sys
from zipfile import ZipFile
import numpy as np
from PIL import Image
from gesture import table, check, digest

def bounds(mask, x, y, w, h):
    a,b = np.where(mask[y:y+h,x:x+w])
    check(len(a)>0, 'empty')
    return tuple(map(int,(x+b.min(),x+b.max(),y+a.min(),y+a.max())))

def measure(data, expected):
    check(digest(data)==expected, 'PNG')
    with Image.open(io.BytesIO(data)) as im:
        check(im.format=='PNG' and im.size==(2560,1376),'size')
        r,g,b=np.asarray(im.crop((1000,680,1700,1160)).convert('RGB'),dtype=np.int16).transpose(2,0,1)
    out=[]
    for u in (0,-10,10):
        blue=(b-r>85+u)&(b-g>65+u)
        green=(g-r>30+u)&(b-r>20+u)&(g<170-u)
        dark=(r<60+u)&(g<60+u)&(b<60+u)
        boxes=[bounds(blue,80,0,120,60),bounds(blue,0,440,250,40),
               bounds(green,90,49,100,29),bounds(dark,450,444,250,7)]
        out.append([(x+1000,X+1000,y+680,Y+680) for x,X,y,Y in boxes])
    return out

def validate(v,x,d):
    for ring,tag,hl,right in v:
        check(ring[:2]==(1124,1141) and ring[2]==704 and 719<=ring[3]<=721, 'ring')
        check(abs(sum(tag[:2])/2-1132)<=1 and tag[1]-tag[0]>=98, 'blue tag')
        check(abs(hl[0]-1110)<=1 and abs(hl[1]-1136)<=1 and hl[2]<735<hl[3], 'HL')
        check(abs(sum(right[:2])/2-x)<=1 and right[1]-right[0]>=96,'black tag')
        check(x==1555+14*(d-24),'April')
        check(abs((x-sum(ring[:2])/2)/(6+d)-14)<0.10,'spacing')

def main(p0,pe):
    f=table('../school81/frames.tsv','bf686e063a958f0addd702490e731e05fa3d0eb438a2e7520bf0626053131763')
    pos=table('../school98/positions.tsv','854c1a0d21e766a550306f80ab6d334143669170fa725610d3c4ce1f16aac2d9')
    cues=table('text-cues.tsv','0bc03753fc006d18fa2fdbc3747b428ccfc1ea99d34083168734745060caafc6')
    def within(k): return 384079<=int(k)<=385366
    rows=[a for a in pos if within(a[0])]
    check([r[:4] for r in rows]==[r for r in f if within(r[0])] and len(rows)==16,'inventory')
    check([r[5] for r in rows]=='24 24 25 26 26 26 26 26 27 26 27 26 26 26 24 25'.split(),'dates')
    output=[]
    with ZipFile(p0) as a, ZipFile(pe) as e:
        aa,ee=a.read('index.json'),e.read('index.json')
        check(digest(aa)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index 00')
        check(digest(ee)=='671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910','index E')
        h=json.loads(aa)['frame_hashes']
        for side,sel,z in [('0',json.loads(aa)['selected'],a),('E',json.loads(ee)['selected_ms'],e)]:
            items=sorted((k,str(t)) for k,t in sel.items() if within(k))
            check(items==[(r[0],r[1]) for r in rows if r[2]==side],'selection')
            check(sorted(fn for fn in z.namelist() if fn.startswith('frames/f') and fn.endswith('.png') and within(fn[8:-4]))==
                  ['frames/f%08d.png'%int(k) for k,t in items],'members')
        for k,t,s,n,_,d,x,*_ in rows:
            check([c[0] for c in cues if int(c[1])<=int(t)<int(c[2])]==[n],'SRT')
            v=measure((e if s=='E' else a).read('frames/f%08d.png'%int(k)),h[k])
            validate(v,int(x),int(d))
            output.append([k,t,s,n,*['%d–%d'%b[:2] for b in v[0]],d,x])
        check(all(str(k) in h for k in [384088,384198,384250]), 'references')
    for j,delta,expected in [(0,42,'ring'),(1,42,'blue tag'),(2,42,'HL'),(3,14,'black tag')]:
        copy=[list(b) for b in v]
        l,r,y,Y=copy[2][j]
        copy[2][j]=(l+delta,r+delta,y,Y)
        try: validate(copy,int(x),int(d))
        except ValueError as err: check(str(err)==expected,'unexpected control')
        else: raise RuntimeError('missed '+expected)
    buf=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    buf.writerow('PNG мс набор SRT кольцо_x синяя_дата_x HL_x чёрная_дата_x апрель вертикаль_x'.split())
    buf.writerows(output)
    print('16 PNG, 3 thresholds, 4 rejected shifts',file=sys.stderr)

if __name__=='__main__':
    main(*sys.argv[1:])
