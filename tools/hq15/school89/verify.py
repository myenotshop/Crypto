"""Fixed evidence audit for the instructors. No trading or student inputs."""
import io, sys, zipfile
from pathlib import Path
from datetime import date, timedelta
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import require, packs, fixed, sha, serial

def peak(g,x,a,b,threshold=137):
    # Skip isolated one-pixel horizontal levels. Check neighbouring thresholds too.
    return next((y for y in range(a,b) if max(g.getpixel((x,i)) for i in (y,y+1))<threshold),None)

def body(g,x,top,base,light):
    require(all(g.getpixel((x+2,i))<137 for i in (top,base)),f'edges {x}')
    v=g.getpixel((x+2,(top+base)//2))
    require(214<=v<=230 if light else 140<=v<=170,f'fill {x} {v}')
    return top if light else base

def single(xs):
    return xs.index(min(xs)) if xs.count(min(xs))==1 else None

def main(p,q,root,jpg):
    stamps,origin,(A,B),clock=packs(p,q)
    fixed('../school89/first.md','c5d413b43e3c32332f5b9917323a860d3ea82041e57ae2a8f1280196c33a3708')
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
    for n in (259189,259240,259316,259400,259555,294213,294380,295207,295240,295855,298292,305000):
        show(n)
    require(cue(259240)==cue(259316)==1416 and cue(259555)==1418 and
            cue(295207)==1642 and cue(295240)==1643 and cue(295855)==1647,'cue drift')
    require(298292 not in stamps and not any(n in stamps and 1650<= (cue(n) or 0)<=1667 for n in clock),'check newly available state')
    def horizon(g,x,w):
        return [y for y in range(246,520)if all(g.getpixel((i,y))<212 for i in range(x,w))]
    require(sorted(n for n in stamps if 295880<=n<=304250)==[295880,303211,304250],'look for closer PNG')
    for n,a,b,c in [(295880,[333],[],[412]),(303211,[],[450],[390]),(304250,[],[450],[390]),(305000,[],[450],[390])]:
        g=image(n).convert('L')
        require([horizon(g,*r)for r in [(1040,1190),(1330,1510),(910,970)]]==[a,b,c],'horizontal')
        print('HH, LH, reference y',n,stamps[n],cue(n),a,b,c)
    require(clock[298292]-rows[1662][1]==13,'post-cue')
    for n,x in [(259316,1275),(295207,1276),(295240,1298)]:
        g=image(n).convert('L')
        hits=[i for i in range(1190,1330) if sum(g.getpixel((i,y))<140 for y in range(950,1110))>=45]
        require(hits==[x],'cursor')
        print('cursor',n,x)
    for n,xs,ys,edges in [
        (259189,[1252,1263,1275],[269,253,287],[(295,406,1),(295,319,0),(319,324,0)]),
        (259240,[1252,1263,1275,1286],[269,253,287,232],[(295,406,1),(295,319,0),(319,324,0),(274,324,1)]),
        (259555,[1214,1225,1237,1248,1260,1271],[285,269,303,249,275,211],[(311,422,1),(311,335,0),(335,340,0),(291,340,1),(291,314,0),(272,314,1)])]:
        g=image(n).convert('L')
        require([peak(g,x,180,360)for x in xs]==ys,'February high')
        closes=[body(g,x,*e)for x,e in zip(xs,edges)]
        require(single(ys[:3])==1 and closes[0]<closes[1]<closes[2],'pair')
        if n==259189:require(peak(g,1286,180,440) is None,'future bar')
        if n==259555:require(ys[5]<ys[3]<ys[1] and closes[4]<closes[1],'two competing explanations')
        print('February',n,'tops',ys,'closes',closes)
    table=[['frame','ms','cue','bar_date','x','high_y','three_bar_peak']]
    for n,x0,cnt in [(294213,1138,19),(294380,1082,19),(295855,1133,23)]:
        g=image(n).convert('L')
        xs=[x0+i*11+int(n==294380 and i>=8) for i in range(cnt)]
        ys=[peak(g,x,360,950)for x in xs]
        require(None not in ys and all([peak(g,x,360,950,t)for x in xs]==ys for t in (115,140)),'unstable')
        loc=[i for i in range(1,cnt-1) if ys[i-1]>ys[i]<ys[i+1]]
        require(single(ys)==15 and sorted(range(cnt),key=ys.__getitem__)[:2]==[15,13],'winner')
        require(17 in loc and loc[-1]!=15 and xs[15]-xs[13]==22,'last local')
        print('May',n,'8 vs 10 gap',ys[13]-ys[15],'local peak indices',loc)
        for i,x in enumerate(xs):
            table.append([n,clock[n],cue(n),(date(2021,4,25)+timedelta(days=i)).isoformat(),x,ys[i],int(i in loc)])
    require(loc[-2:]==[17,19] and single(ys[:18])==single(ys[:20])==single(ys[:22])==15,'boundary sensitivity')
    fake=ys[:];fake[13]=ys[15]
    require(single(fake) is None,'no arbitrary tie')
    fake[13]-=1
    require(single(fake)==13,'inversion')
    g=image(295855).convert('L')
    closes=[body(g,*v)for v in [(1276,490,531,1),(1287,490,507,0),(1298,507,570,0),(1331,730,733,1),
                                 (1342,725,730,1),(1353,725,805,0),(1364,805,815,0),(1375,815,889,0)]]
    require(max(g.getpixel((x,802))for x in range(1165,1315))<137,'LL')
    require(peak(g,1331,800,852)==800 and g.getpixel((1331,836))<137 and g.getpixel((1331,837))>=137,'false wick')
    require([y>802 for y in closes]==[False]*5+[True]*3,'CONF')
    print('LL y 802, closes 8,9,10 and 13-17 May',closes)
    require(sha(jpg.read_bytes())=='19aeb799ac76d4a281f3ab6c379b0e2fe405c17943b014ff876ed19d889c5d1a','late JPG')
    for im,x,y in [(image(303211),1279,450),(image(304250),1279,450),(image(305000),1279,450),(Image.open(jpg).convert('RGB'),1290,465)]:
        g=im.convert('L')
        require([i for i in range(y-5,y+6)if max(g.getpixel((j,i))for j in range(1330,1510))<212]==[y],'BOS')
        require(peak(g,x-22,y-12,y+12)==y+1,'nearest')
        require(peak(g,x,y+65,y+115)==y+98 and peak(g,x-11,y+22,y+49)==y+35,'wick bases')
        for dy in (-6,-3,0,2,4):
            def red(i):
                r,b,c=im.getpixel((i,y+dy))
                return r-max(b,c)>45
            ink=[i for i in range(x-30,x+40) if red(i)]
            center=(max(ink)+min(ink))/2
            require(len(ink)>=16 and abs(center-x)<=1 and abs(center-(x-22))>20,'marker')
            if not dy:print('marker x, bar x, BOS y, alternate x',center,x,y,x-22)
    out=here/'extrema.tsv'
    if sys.argv[5:]==['--generate']:out.write_bytes(serial(table).encode())
    require(out.read_bytes()==serial(table).encode(),'evidence changed')
    print('PASS',len(table)-1,'bar views. Teacher evidence only.')
if __name__=='__main__':main(*map(Path,sys.argv[1:5]))
