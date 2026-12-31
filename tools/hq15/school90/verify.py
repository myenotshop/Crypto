"""Fixed evidence audit for the instructors. No trading or student inputs."""
import io, sys, zipfile
from pathlib import Path
from datetime import date, timedelta
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import require, packs, fixed

def body(g,x,top,base,light):
    require(all(g.getpixel((x+2,i))<137 for i in (top,base)),f'edges {x}')
    v=g.getpixel((x+2,(top+base)//2))
    require(214<=v<=230 if light else 140<=v<=170,f'fill {x} {v}')
    return top if light else base

def main(p,q,root):
    stamps,origin,(A,B),clock=packs(p,q)
    fixed('../school90/first.md','a42eaf2dcc4b70b60166157d8569ef5601dd4968579b4e695ff945000eb8f98c')
    raw=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    rows={int(i):(int(a),int(b),note,cards)for i,a,b,note,cards in (x.split('\t') for x in raw)}
    files=[zipfile.ZipFile(x) for x in (p,q)]
    def image(n):
        require(n in stamps and clock[n]==stamps[n],f'PNG {n}')
        return Image.open(io.BytesIO(files['0' not in origin[n]].read(f'frames/f{n:08}.png'))).convert('RGB')
    def cue(n):
        return next((k for k,(a,b,*_) in rows.items() if a<=clock[n]<b),None)
    def show(n):
        print('frame, ms, SRT, note, cards',n,clock[n],cue(n),rows.get(cue(n),())[2:])
    for n in (154097,154281,154591,156852,157166,157364,254407,254482,257444,258271,270566,270612,270811,270856,270869,270936,271125,271127,271178,271281,271385,271906,273254,384566):
        show(n)
    require([cue(n) for n in (154281,154591,157166,157364)]==[784,785,801,803],'drawing')
    require([cue(n)for n in (270856,270869,270936,271125,271178,271281)]==[1492,1492,1493,1494,1494,1494],'pointer timing')
    for n in (253564,253581,253722,253741,254849,255003,255230,271933,272088,272132,272221,272222,272429,272430,272490,272771):
        require(n not in stamps,'recheck actual PNG')
        print('log only, ms, SRT',n,clock[n],cue(n))
    require([cue(n) for n in (272088,272132,272221,272222,272429,272430,272490)]==[1499,1499,None,None,None,None,None],'gap')
    for n,signs in [(152883,[1,1]),(153293,[-1,1]),(154097,[-1,-1]),(154591,[-1,-1]),(157166,[-1,-1]),(157364,[-1,-1])]:
        a=image(n)
        for xy,s in zip([(1120,565),(1190,689)],signs):
            r,g,b=a.getpixel(xy)
            require(s*(g-r)>35,'color change')
        print('body 2 / body 3 green +1 red -1',n,cue(n),signs)
    def measure(a,x,sign):
        ys=[y for y in range(390,775)if (lambda r,g,b:sign*(g-r)>23)(*a.getpixel((x,y)))]
        return (min(ys),max(ys)) if ys else None
    def level(g,y,x,w):
        require(max(g.getpixel((i,y))for i in range(x,w))<160,f'line {y}')
    for n in [154591,156852,157364]:
        a=image(n)
        level(a.convert('L'),527,1210,1230 if n==154591 else 1600)
        spans=[measure(a,x,s)for x,s in [(1074,1),(1128,-1),(1180,-1),(1550,1)]]
        require(spans==[(486,623),(480,621),(614,757),None if n==154591 else (452,591)],'drawing changed')
        print('drawing',n,spans)
    for n,count in [(154281,1),(157166,2)]:
        a=image(n)
        boxes=[]
        for x0,y0,x1,y1 in [(1015,402,1180,600),(1480,365,1660,627)]:
            pts=[(x,y)for x in range(x0,x1)for y in range(y0,y1)
                 if (lambda r,g,b:r-g>55 and g<66 and b<72)(*a.getpixel((x,y)))]
            if len(pts)>500:boxes.append([(min(v),max(v))for v in zip(*pts)])
        require(len(boxes)==count,'author annotations')
        print('red ink windows',n,boxes)
    def green(n,x,y,expected):
        a=image(n)
        hits=[i for i in range(x-30,x+31)if (lambda r,g,b:g-r>35 and b-r>20)(*a.getpixel((i,y)))]
        mid=(max(hits)+min(hits))/2 if hits else None
        require(mid==expected and (not hits or len(hits)>=22),'marker')
        print('green',n,y,mid)
    for p in [(254482,1115,995,None),(254482,1618,721,1618.5),(258271,1073,934,1072.5),
              (271906,1142,757,None),(273254,1158,659,1158.5)]:
        green(*p)
    for n,x in [(270856,1359),(270869,1359),(270936,1371),(271125,1307),(271127,1307),(271178,1286),(271281,1286)]:
        g=image(n).convert('L')
        hits=[i for i in range(1230,1401) if sum(g.getpixel((i,y))<140 for y in range(950,1110))>=45]
        require(hits==[x],f'cursor {n} {hits}')
        print('cursor',n,x)
    jan=[894,910,926,942,957,973,989,1005,1020,1036,1052,1067,1083,1099,1115,1130,1146,1162,1177,1193,1209,1225,1240,1256,1272,1288,1303,1319,1335,1350,1366,1382,1398,1413]
    feb=[1118,1130,1141,1153,1164,1176,1187,1199,1210,1222,1233,1245,1256,1267,1279,1290,1302,1313,1325,1336,1348,1359,1371]
    def unique(ys):
        v=max(ys)
        return ys.index(v) if ys.count(v)==1 else None
    for n,xs,d,idx,want in [(254482,jan,date(2021,1,8),14,995),(270869,feb,date(2021,2,21),7,654)]:
        g=image(n).convert('L')
        for t in (115,137,140):
            # Only the band where the low can win. The dashed cursor is not a wick.
            ys=[max([y for y in range(590,1030 if n==254482 else 820)if g.getpixel((x,y))<t],default=0) if (n,x)!=(270869,1359) else 0 for x in xs]
            require(unique(ys)==idx and abs(ys[idx]-want)<=1,f'low {n} {ys}')
        print('low',n,d+timedelta(days=idx),xs[idx],ys[idx], 'runner up',sorted(ys)[-2])
        copy=ys[:];copy[0]=want
        require(unique(copy)==None,'tie')
        copy[0]+=1
        require(unique(copy)==0,'inversion')
    g=image(254482).convert('L')
    for v in [(1099,752,922,0),(1115,845,922,1),(1193,863,940,0),(1209,829,940,1)]:body(g,*v)
    require([max(y for y in range(920,1030)if g.getpixel((x,y))<137)for x in (1099,1115,1193,1209)]==[951,995,981,959],'Jan alternatives')
    g=image(258271).convert('L')
    for v in [(1061,707,866,0),(1072,793,866,1),(1130,811,883,0),(1141,779,883,1)]:body(g,*v)
    level(g,934,1180,1290)
    require(g.getpixel((1130,921))<137 and g.getpixel((1130,922))>=137,'other low')
    g=image(270612).convert('L')
    require(body(g,1359,235,286,0)==286 and min(g.getpixel((1371,i))for i in range(213,400))>=137,'third not present')
    g=image(273254).convert('L')
    for v in [(1159,586,609,0),(1170,501,609,1)]:body(g,*v)
    g=image(271385).convert('L')
    require(max(y for y in range(640,677)if g.getpixel((1286,y))<137)==641,'second candle lower shadow')
    def results(label,bars,y,sign,counts):
        closes=sum((y-c)*sign>0 for o,c in bars)
        bodies=sum(max((y-o)*sign,(y-c)*sign)>0 for o,c in bars)
        require((closes,bodies)==counts,label)
        print(label,'open/close',bars,'beyond line at close / some body',closes,bodies)
    for n,y,left,right,sign,edges,counts in [
        (254482,509,1180,1290,1,[(1382,350,629,1),(1398,348,350,1),(1413,348,409,0)],(3,3)),
        (270869,299,1240,1320,1,[(1348,235,326,1),(1359,235,286,0),(1371,286,364,0)],(2,3)),
        (271385,677,1150,1240,1,[(1266,493,755,1),(1286,493,640,0),(1307,640,863,0)],(2,3)),
        (384566,712,1450,1540,-1,[(1555,681,729,0),(1569,729,778,0),(1583,545,778,1)],(2,3))]:
        g=image(n).convert('L')
        level(g,y,left,right)
        results(n,[(b if light else a,body(g,x,a,b,light))for x,a,b,light in edges],y,sign,counts)
    schematic=[spans[0][::-1],spans[1],spans[2]]
    results('drawing before',schematic,527,1,(1,2))
    results('drawing after',schematic+[spans[3][::-1]],527,1,(2,3))
    print('PASS. Teacher evidence only. No inference about new charts.')
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))
