"""Recheck named teacher frames. This is not a detector for unseen charts."""
import sys, io, json
from itertools import product
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image
from source_clock import ROOT, require, sha, tsv, srt

# Hand-read horizontal axis labels (April 2021); verify ink and fit daily spacing.
axes={
 285831:([13,16,19,22,25],[1140,1211,1283,1354,1425],'84a2b8c668dbb344e06a8fb5756ae46dea05b62b865e65c6a0e347b0f77ecfb2'),
 285989:([16,19,22,25,28],[1126,1197,1269,1340,1411],'bc827f0cf11e3cb57abb7c40c732a49d52d3fe62594c4ccb1714d671685e951d'),
 384566:([6,11,16,21],[1301,1372,1442,1513],'fef0b21dffcf39028377e2a6b066c3a6fe904e0e20c078665c62058790a4f16e')}
march=[(13,1348,326,235),(14,1359,235,286),(15,1371,286,364)]
views={
 270566:(299,1240,1320,march[:1]),
 270612:(299,1240,1320,march[:2]),
 270735:(299,1240,1320,march[:2]),
 270811:(299,1240,1320,march),
 285831:(770,1100,1180,[(22,1354,614,711),(23,1378,711,739),(24,1401,739,787)]),
 285989:(693,1100,1180,[(22,1269,537,634),(23,1292,634,662),(24,1316,662,710),(25,1340,710,758),(26,1363,758,528)]),
 384566:(712,1340,1430,[(24,1555,681,729),(25,1569,729,778),(26,1583,778,545)])}

def side(o,c,y,d):
    return int(d*(c-y)>0),int(max(d*(o-y),d*(c-y))>0)

def axis(g,n):
    days,xs,digest=axes[n]
    masks=np.array([g[1135:1148,x-10:x+11]<151 for x in xs])
    require(sha(masks.tobytes())==digest,'date patches')
    centers=[]
    for x,m in zip(xs,masks):
        cols=np.where(m)[1]
        centers.append(x-10+(cols.min()+cols.max())/2)
    step,start=np.polyfit(days,centers,1)
    require(step>13 and all(abs(step*d+start-x)<1 for d,x in zip(days,centers)),'axis residual')
    return lambda d,x: abs(step*d+start-x)<1.6

def measure(g,n):
    level,left,right,bars=views[n]
    require([j for j in range(level-2,level+3) if np.max(g[j,left:right])<138]==[level],'level')
    d=1 if n in axes else -1  # down positive y
    fits=axis(g,n) if n in axes else None
    result=[]
    for day,x,o,c in bars:
        if fits:
            require(fits(day,x) and not fits(day+1,x) and not fits(day-1,x),'day')
        top,base=sorted((o,c))
        col=g[:,x+2]
        require(max(col[top],col[base])<138,'body contour')
        med=np.median(col[top+1:base])
        require((140<=med<=170 if c>o else 214<=med<=230),'direction')
        flags=side(o,c,level,d)
        for a,b,h in product(range(-2,3),repeat=3):
            require(side(o+a,c+b,level+h,d)==flags,'sensitive to edge')
        result.append([day,x,level,o,c,*flags])
    for x in {285831:[1425,1449],285989:[1387]}.get(n,[]):
        col=g[480:890,x+2].astype(int)
        require(sum((abs(col-154)<7)|(abs(col-225)<7))<5,'future body')
    if n not in axes:
        for _,x,_,_ in march[len(bars):]:
            require(np.min(g[223:375,x+2])>231,'future March body')
    if n in (285831,285989):
        for (_,x,o,c),end in zip(bars,[766,905] if n==285831 else [688,828]):
            require(np.max(g[c:end+1,x])<138 and g[end+1,x]>138,'wick')
        require(side(bars[1][2],end,level,d)!=tuple(result[1][-2:]),'wick fakes break')
    return result

def refs():
    p=ROOT/'../../../учебная-база/видео-разборы/v2/parts/03b92f8fc18f1c7aead924192f6cfd53bc34ba2b2600c944d9481070b7a224ea/58251733f6836c5f1dabfeefff9359f7183ef181b362fdcd695c588593c0a98f.json'
    raw=p.read_bytes()
    require(sha(raw)==p.stem,'original record')
    item=json.loads(raw)[24]['Claude Code']
    require((item['first'],item['last'])==(285484,285837) and
            '22–24 апреля, закрытые телом ниже уровня' in item['observations'],'record B')
    tag='270:285831:z:E:4763850'
    found=[(int(r[0]),k) for r in tsv('screen-b.tsv') for k in (8,10) if tag in r[k].split(',')]
    require(found==[(i,8 if i==1586 else 10) for i in (1574,1576,1579,1580,1586,1589,1591)],'all B links')
    require(285831<=item['last']<285989,'later view')
    return found

def main(p0,pe,*args):
    found=refs()
    src=(ROOT/'../../../курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(src)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','SRT')
    lines=srt(src)
    stamps={int(n):(int(t),who,s) for n,t,who,s in tsv('../school81/frames.tsv')}
    measured={}
    with ZipFile(p0) as z, ZipFile(pe) as e:
        raw=z.read('index.json')
        require(sha(raw)=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index')
        keys=json.loads(raw)['frame_hashes']
        require(len(keys)==16673,'manifest')
        require(sha(e.read('index.json'))=='671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910','E')
        for n in views:
            t,who,s=stamps[n]
            require(who in ('0','E') and t==round(n*1000/60),'address')
            require([str(i) for i,a,b,_ in lines if a<=t<b]==([] if s=='-' else [s]),'cue')
            png=(z if who=='0' else e).read('frames/f%08d.png'%n)
            require(sha(png)==keys[str(n)],'image')
            with Image.open(io.BytesIO(png)) as im:
                require(im.size==(2560,1376),'geometry')
                g=np.array(im.convert('L'))
            measured[n]=measure(g,n)
            if n==285831:
                for y,x in [(770,1110),(614,1356),(1138,1354)]:
                    other=g.copy()
                    other[y,x]=255 if other[y,x]<151 else 0
                    try: measure(other,n)
                    except ValueError: continue
                    raise ValueError('mutation missed')
    for lo,hi,inside in [(270566,270612,[]),(270735,270811,[]),(285831,285989,[285838])]:
        require([i for i in range(lo+1,hi) if str(i) in keys]==inside,'interval')
        require(all(i not in stamps for i in inside),'missing local')
    require(lines[1492-1][1]-stamps[270811][0]==503,'third already visible')
    require(lines[1588-1][1]-stamps[285989][0]==1577,'before response')
    require([r[-2:] for r in measured[285831]]==[[0,0],[0,0],[1,1]],'22-24')
    require([r[-2:] for r in measured[285989][:3]]==[r[-2:] for r in measured[285831]],'same dates')
    for n in (270811,285989,384566):
        require([r[-2:] for r in measured[n][-3:]]==[[1,1],[1,1],[0,1]],'count')
    if args:
        require(args==('--links',),'usage')
        print('номер','часть','линия','кадр','время_кадра','роль','основание','ограничение',sep='\t')
        for i,k in found:
            _,a,b,_=lines[i-1]
            t=stamps[285831][0]
            mode='внутри' if a<=t<b else ('позже' if t>=b else 'раньше')
            require((mode=='внутри')==(k==8),'reference timing')
            if i<=1580: gate='поздний кадр, для выбора без будущего исключить'
            elif i==1586: gate='первый выход 24-го, 25-го и 26-го ещё нет'
            else: gate='ранний кадр, не доказывает вторую и третью'
            print(i,270,'B',285831,t,mode,'ниже BOS закрылось только тело 24 апреля из 22–24',gate,sep='\t')
        return
    print('кадр','мс','реплика','направление','день','x','y_уровня','y_откр','y_закр','закрытие_за','часть_за',sep='\t')
    for n,rows in measured.items():
        t,_,s=stamps[n]
        for row in rows:
            print(n,t,s,'вниз' if n in axes else 'вверх',*row,sep='\t')
    print('B links',found,'bars',sum(map(len,measured.values())),file=sys.stderr)
if __name__=='__main__':main(*sys.argv[1:])
