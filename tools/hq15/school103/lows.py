"""Compare the three neighbouring wicks. No fitting to the obscured tip."""
import csv
import io
import json
import sys
from zipfile import ZipFile
import numpy as np
from PIL import Image
from gesture import HERE, check, digest, table

def background(a,x,end,limit):
    # A separate diagonal annotation crosses the column BELOW a light gap.
    clean=(a[end+1:limit+1,x-1:x+2,:].min(axis=(1,2))>=220)
    gaps=np.flatnonzero(~clean)
    check(len(gaps)>0 and gaps[0]>=30,'below')
    check(gaps[-1]-gaps[0]+1==len(gaps) and gaps[-1]<len(clean)-30,'background')
    stripe=a[end+1+gaps,x]
    check((stripe[:,1]-stripe[:,0]).max()>65,'green crossing')
    return int(gaps[0]),end+1+int(gaps[0]),end+1+int(gaps[-1])

def scan(data,h,u):
    check(digest(data)==h,'PNG')
    with Image.open(io.BytesIO(data)) as im:
        check(im.format=='PNG' and im.size==(2560,1376),'format')
        a=np.asarray(im.crop((0,0,720,1160)).convert('RGB'),dtype=np.int16)
        r,g,b=a.transpose(2,0,1)
    dark=(r<125+u)&(abs(g-r)<18+u)&(abs(b-r)<25+u)
    def pair(y,lo,hi):
        x=np.flatnonzero(dark[y,lo:hi])+lo
        check(len(x)==2 and x[1]-x[0]==34,'body')
        return int(x.mean())
    p=np.flatnonzero(dark[360,190:400])+190
    check(len(p)==5 and p[2]-p[1]==p[4]-p[3]==34,'edges')
    x=int(p[0])
    cols=[pair(310,x-24,x+24),pair(360,x+22,x+65),pair(360,x+65,x+115)]
    lows=[]
    edges=[]
    for c in cols:
        bands=np.flatnonzero(dark[297:540,c-17:c+18].sum(axis=1)>31)+297
        check(len(bands)>0,'bottom edge')
        y=int(bands[-1])+1
        edges.append(y-1)
        check(dark[y,c],'wick')
        end=y+int(np.flatnonzero(~dark[y:669,c])[0])-1
        check(not dark[y:end+1,c-1].any() and not dark[y:end+1,c+1].any(),'thin')
        lows.append(end)
    line=np.flatnonzero(dark[550:665,400:700].sum(axis=1)>270)+550
    check(len(line)==1,'BOS')
    blue=(b-r>80)&(b-g>60)
    mark=[]
    for y in (1127,608):
        q=np.flatnonzero(blue[y,180:445])+180
        mark.append(float((q[0]+q[-1])/2) if len(q) else None)
    clear=[background(a,cols[i],lows[i],lows[1]) for i in (0,2)]
    return (cols,lows,int(line[0]),mark),edges,clear

def validate(k,m):
    cols,(a,b,c),line,mark=m
    check(all(44<=r-l<=45 for l,r in zip(cols,cols[1:])),'grid')
    check(b-max(a,c)>=106,'comparison')
    check(b<line,'hidden tip')
    if k==285659:
        check(all(n is not None and abs(n-cols[1])<=1 for n in mark),'anchor')

def main(p0,pe):
    f=table('../school81/frames.tsv','bf686e063a958f0addd702490e731e05fa3d0eb438a2e7520bf0626053131763')
    cues=table('text-cues.tsv','0bc03753fc006d18fa2fdbc3747b428ccfc1ea99d34083168734745060caafc6')
    rows=[(int(i),t,n) for i,t,s,n in f if 285483<=int(i)<=285659 and s=='E']
    check([r[0] for r in rows]==[285483,285484,285659],'frames')
    source='58251733f6836c5f1dabfeefff9359f7183ef181b362fdcd695c588593c0a98f'
    path=next((HERE/'../../../учебная-база/видео-разборы/v2/parts').glob('*/'+source+'.json'))
    data=path.read_bytes()
    check(digest(data)==source,'archive')
    d=json.loads(data)
    for i,k,field,quote in [(14,'Claude Code','gaps','Точная свеча минимума не установлена'),
                             (14,'Claude Code','gaps','пт 26 мар'),(14,'Claude Code','gaps','чт 25 мар'),
                             (19,'Claude Code','observations','подсвечено чт 25 Мар'),
                             (19,'Codex','observations','на последнем HL от 25 марта'),
                             (21,'Codex','observations','у её начала на HL от 25 марта'),
                             (24,'Codex','observations','50 452,1'),(24,'Codex','observations','50 234,0')]:
        check(quote in d[i][k][field],'source '+quote)
    result=[]
    with ZipFile(p0) as z0, ZipFile(pe) as ze:
        a,b=z0.read('index.json'),ze.read('index.json')
        check(digest(a)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','00')
        check(digest(b)=='671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910','E')
        for k,t,n in rows:
            check(json.loads(b)['selected_ms'][str(k)]==int(t),'time')
            check([c[0] for c in cues if int(c[1])<=int(t)<int(c[2])]==[n],'SRT')
            img=ze.read('frames/f%08d.png'%k)
            h=json.loads(a)['frame_hashes'][str(k)]
            for u in (0,-8,8):
                m,edges,clear=scan(img,h,u)
                validate(k,m)
                xs,ys,line,mark=m
                result.append([k,t,n,u,*xs,*ys,ys[1]-max(ys[0],ys[2]),line,*mark,*edges,*clear[0],*clear[1]])
    for label,trial in [('comparison',(xs,[424,485,485],line,mark)),('comparison',(xs,[600,591,485],line,mark)),
                        ('grid',(xs[::-1],ys,line,mark)),('anchor',(xs,ys,line,[357,312])),
                        ('hidden tip',(xs,ys,ys[1],mark))]:
        try: validate(k,trial)
        except ValueError as e: check(str(e)==label,'control')
        else: raise RuntimeError('missed '+label)
    for j in (1,75,104):
        sample=np.full((122,3,3),237,dtype=np.int16)
        sample[39:61]=(8,98,85)
        sample[j,1]=67
        try: background(sample,1,0,111)
        except ValueError: pass
        else: raise RuntimeError('missed background')
    writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    writer.writerow('PNG мс SRT порог x24 x25 x26 y24 видимый_y25 y26 разница BOS_y дата_x ручка_x тело24_y тело25_y тело26_y фон24 штрих24_от штрих24_до фон26 штрих26_от штрих26_до'.split())
    writer.writerows(result)
    print('3 PNG, 3 thresholds, 8 rejected substitutions',file=sys.stderr)

if __name__=='__main__':
    main(*sys.argv[1:])
