"""Local reading of the schematic around SRT 1233. No receipt of new media."""
import io,json,sys
from zipfile import ZipFile
from PIL import Image
import numpy as np
from gesture import check, digest, table

def runs(mask):
    xs=np.flatnonzero(mask)
    return [(int(g[0]),int(g[-1])) for g in np.split(xs,np.where(np.diff(xs)>1)[0]+1) if len(g)]

def read(rgb,offset=0):
    r,g,b=rgb.transpose(2,0,1)
    ink=(r-g>46+offset)&(r-b>33+offset)&(g<100-offset)
    gray=(r<226-offset)&(abs(r-g)<14)&(abs(g-b)<14)
    y0=np.flatnonzero(gray[724:752,920:1065].sum(axis=1)>132)+724
    check(y0.tolist()==[739],'reference')
    y=int(y0[0])
    long=bool(gray[y,1390:1630].sum()>220)
    # Find five separate arcs from their ten sides on a row above the troughs.
    parts=runs(ink[605,1100:1650])
    check(len(parts)==10,'branches')
    xs=[1100+(l+h)//2 for l,h in parts]
    points=[]
    for left,right in zip(xs[::2],xs[1::2]):
        v,u=np.where(ink[605:760,left:right+1])
        check(len(v)>0,'empty')
        at=u[v==v.max()]+left
        x0,x1=int(at.min()),int(at.max())
        check(left<x0<=x1<right,'trough')
        points.append((x0,x1,int(v.max())+605))
    cross=[l+1670 for l,h in runs(ink[y,1670:1850])]
    return y,points,cross,long

def validate(k,ans):
    y,pts,cr,long=ans
    check(len(pts)==5 and y==739,'count')
    for (a,b,j),(x,v) in zip(pts,[(1175,722),(1300,648),(1412,701),(1500,697),(1615,646)]):
        check(abs(j-v)<=2 and abs((a+b)/2-x)<=4 and y-j>=15,'geometry')
    expected=[] if k<230460 else [1706] if k<230556 else [1706,1782]
    check(len(cr)==len(expected) and all(abs(x-v)<=2 for x,v in zip(cr,expected)),'crossings')
    check(long==(k>=230640),'extension')

def main(path):
    cues=table('text-cues.tsv','0bc03753fc006d18fa2fdbc3747b428ccfc1ea99d34083168734745060caafc6')
    frames=table('../school81/frames.tsv','bf686e063a958f0addd702490e731e05fa3d0eb438a2e7520bf0626053131763')
    group=[(int(k),int(t),s) for k,t,side,s in frames if 230315<=int(k)<=231235]
    print('кадр мс SRT BOS_y y1 y2 y3 y4 y5 минимум_зазора пересечения_x продление'.replace(' ','\t'))
    with ZipFile(path) as z:
        raw=z.read('index.json')
        check(digest(raw)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','manifest')
        idx=json.loads(raw)
        check([(k,t) for k,t,s in group]==sorted((int(k),t) for k,t in idx['selected'].items() if 230315<=int(k)<=231235),'inventory')
        for k,t,s in group:
            tags=[c[0] for c in cues if int(c[1])<=t<int(c[2])]
            check(tags==([] if s=='-' else [s]),'cue')
            name=f'frames/f{k:08d}.png'
            check(z.namelist().count(name)==1,'unique')
            data=z.read(name)
            check(digest(data)==idx['frame_hashes'][str(k)],'hash')
            with Image.open(io.BytesIO(data)) as im:
                check(im.size==(2560,1376),'size')
                a=np.asarray(im.crop((0,0,1850,760)).convert('RGB'),dtype=np.int16)
            for delta in (-6,6,0):
                ans=read(a,delta)
                validate(k,ans)
            y,pts,cr,long=ans
            ys=[v for _,_,v in pts]
            print(k,t,s,y,*ys,y-max(ys),','.join(map(str,cr)) or '-',int(long),sep='\t')
            if k==230556:
                for tag,v in [('count',(y,pts[1:],cr,long)),('geometry',(y,[(1174,1175,y),*pts[1:]],cr,long)),
                              ('geometry',(y,list(reversed(pts)),cr,long)),('crossings',(y,pts,cr[:1],long)),
                              ('extension',(y,pts,cr,True))]:
                    try:
                        validate(k,v)
                    except ValueError as e:
                        check(str(e)==tag,'wrong reason')
                    else:
                        raise ValueError('undetected '+tag)
    print(len(group),'images, 3 thresholds, 5 rejections',file=sys.stderr)
if __name__=='__main__':
    main(sys.argv[1])
