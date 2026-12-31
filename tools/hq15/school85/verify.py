"""Reconcile timestamps, availability, zoom subsets and selected visible geometry."""
from pathlib import Path
import sys, json, zipfile, io
from collections import Counter
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import packs,sha,fixed,serial,require

def lines(im,x1,x2,y1,y2):
    return [y for y in range(y1,y2) if max(im.getpixel((x,y)) for x in range(x1,x2))<212]

def bottom(im,box,threshold=35):
    a,b,c,d=box
    return max(y for x in range(a,b) for y in range(c,d)
               if (lambda r,g,_:r-g>threshold and g<183)(*im.getpixel((x,y))))

def geometry(pic,jpg):
    def jpgfile(name,digest):
        data=(jpg/(name+'.jpg')).read_bytes()
        require(sha(data)==digest,name)
        im=Image.open(io.BytesIO(data)).convert('RGB')
        require(im.size==(2560,1376),name)
        return im
    first=jpgfile('00-16-40','7114b13270a15682f891829d6e8825a0f09c0f2d4f2a7796c6dd07d3f23c5186')
    second=jpgfile('00-19-12','c92f3c78b6348cf0a0783ae598e481d4f60f098fd798c50ed87035fab2b0542e')
    third=jpgfile('01-22-51','19aeb799ac76d4a281f3ab6c379b0e2fe405c17943b014ff876ed19d889c5d1a').convert('L')
    box=(890,923,495,553)
    for image,x1,x2,want,roi in [(first,902,980,[360,596,653,693,733,833],(997,1025,598,648)),(second,703,747,[360,609,669,711,754,858],box)]:
        grid=lines(image.convert('L'),x1,x2,296,920)
        require(grid==want,'grid')
        y=[bottom(image,roi,t) for t in [25,35,50]]
        require(max(y)-min(y)<=1,'unstable tip')
        depth=(y[1]-grid[0])/(grid[-1]-grid[0])
        print('JPG levels',grid,'red tip',y,'depth by grid',depth)
        require(.55<depth<.60 if x1==902 else .33<depth<.37,'depth')
    plain=pic(69878)
    require(bottom(plain,box)==533 and bottom(plain,(656,706,803,889))==860,'second illustration')
    print('69878 no grid, red previous low and pullback y 860,533')
    pre=pic(295880).convert('L')
    post=pic(315625).convert('L')
    require(lines(pre,1070,1240,280,380)==[333],'earlier HH')
    require(lines(third,1050,1210,290,365)==[] and lines(third,1330,1560,435,480)==[465],'upper level')
    require(lines(third,810,1011,680,726)==[704] and lines(third,1140,1310,769,810)==[795],'HL LL')
    require(lines(post,1540,1720,391,480)==[426] and lines(post,1340,1490,280,338)==[],'later LH')
    require(lines(post,1729,1796,537,775)==[556,596,612,628,651,746],'example grid')
    print('295880 HH y333 | JPG LH y465 old HL y704 LL y795 | 315625 LH y426, grid inverted')
    im=pic(284689).convert('L')
    require(lines(im,1110,1300,821,857)==[837],'BOS')
    yy=[]
    for x in (1330,1408):
        tip=max(y for y in range(805,971) if im.getpixel((x,y))<125)
        require(all(im.getpixel((x,y))<125 for y in range(823,tip+1)),'broken wick')
        require(all(im.getpixel((u,y))>180 for u in (x-1,x+1) for y in range(838,tip+1)),'width')
        yy.append(tip)
    require(yy==[843,934],'two wick ends')
    print('284689 y837, x1330 y843, x1408 y934, beyond by',*(y-837 for y in yy))
    # Compare only fixed landmarks. The level is never used to fit the scale.
    def mark(g,x,y):
        require(g.getpixel((x,y))<131 and g.getpixel((x,y+1))>=131,('edge',x,y))
    mid=pic(285989).convert('L')
    require(lines(mid,780,1150,681,702)==[693],'level after edit')
    ref=[622,640,612,707,783,805,843,934]
    for frame,g,xs,ys,h in [
        ('284689',im,[1326,1342,1358,1373,1388,1404,1330,1408],ref,837),
        ('285989',mid,[1169,1193,1216,1240,1264,1288,1174,1292],[427,451,414,537,634,662,711,828],693),
        ('JPG',third,[1044,1055,1066,1088,1099,1047,1102],[556,569,549,671,686,713,778],704)]:
        for x,y in zip(xs,ys):mark(g,x,y)
        # Fourth body has an overlapping red stroke in the JPG. Use the
        # common edge at the next body instead.
        if frame=='JPG':
            mark(g,1088,617)
            ys.insert(3,617)
        scale=(ys[-1]-ys[-2])/(ref[-1]-ref[-2])
        residual=max(abs(y-ys[-2]-(r-ref[-2])*scale) for y,r in zip(ys[:6],ref[:6]))
        delta=ys[-2]+(837-ref[-2])*scale-h
        print(frame,'fixed y',ys,'max body residual',round(residual,3),'level above old prediction',round(delta,3))
        require(residual<2.1 and (frame=='284689' or delta>4),'alignment')
    edits=[]
    for f,h,points in [(285484,642,[(1373,669),(1597,1045),(1542,419),(1586,508),(1631,663)]),
                       (285659,608,[(1383,667),(1606,1044),(1552,418),(1596,507),(1641,662)])]:
        g=pic(f).convert('L')
        require(lines(g,800,1260,591,657)==[h],'edit level')
        for x,y in points: mark(g,x,y)
        edits.append([h]+[y for x,y in points])
    change=[a-b for a,b in zip(*edits)]
    require(change==[34,2,1,1,1,1],'edit')
    print('285484 to 285659 upward pixels, BOS, two tips, three bodies',change)
    require(pic(358182).size==(2560,1376),'panel check')
    print('358182 one chart by visual review, size 2560x1376')

def main(p,q,jpg):
    stamps,origin,(A,B),clock=packs(p,q)
    table=fixed('../school79/timeline.tsv','c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65')[1:]
    rows={int(n):(int(lo),int(hi)) for n,lo,hi,*_ in (line.split('\t') for line in table)}
    def locate(t):
        matches=[k for k,(lo,hi) in rows.items() if lo<=t<hi]
        require(len(matches)<=1,'ambiguous')
        return matches[0] if matches else '-'
    with zipfile.ZipFile(q) as z:
        logs=[{i['label']:set(i['images']) for i in json.loads(z.read('notes/'+side+'.json'))} for side in 'AB']
    route=[['SRT','участок','мс','деталь_81','привязка','часть','в_увеличении']]
    summary=[['от','до','SRT','кадр','часть','общая_выборка','увеличено_A','увеличено_B','общие_увеличения','PNG_до','PNG_после']]
    specs=fixed('../school81/locate.tsv','5c36f8f974005ad141e3cb329f8ab2fde6e9a4403fa29979d3f2d0877ab56f7c')[1:]
    first=fixed('../school85/first.txt','88534b2ebdbb537f607f48617a6fcd5587bbe39d4afc66dd6d694b3ad16b5bce')
    base=[tuple(map(int,s.split()[:4])) for s in specs if int(s.split()[0]) not in {1352,1813,2017}]
    require(len(base)==19 and [(x,n) for x,y,k,n in base]==[tuple(map(int,s.split('|')[:2])) for s in first],'focus')
    targets={int(n):(int(x),int(f),int(t),src) for n,_,x,f,t,src in (s.split('\t') for s in fixed('../school81/targets.tsv','0fdb858602b13d6fddf114c62215851e8f16472b3adf90ee965ecb5875c4b2a0')[1:])}
    own={}
    for j in range(378):
        pair=[log[f'part-{j}'] for log in logs]
        require(pair[0]==pair[1],'unequal base sample')
        for n in pair[0]: require(own.setdefault(n,j)==j,'duplicate part')
    def fmt(ns):return ','.join(map(str,sorted(ns))) or '-'
    for x,y,k,n in base:
        lo,hi=rows[x][0],rows[y][1]
        require(not any(lo<=t<hi for t in stamps.values()),'found PNG')
        require(n in A[k]&B[k] and locate(clock[n])==k,'anchor')
        j=own[n]
        z1,z2=[l.get(f'zoom-{j}',set()) for l in logs]
        before=max((t,u) for u,t in stamps.items() if t<lo)[1]
        after=min((t,u) for u,t in stamps.items() if t>=hi)[1]
        summary.append([x,y,k,n,j,len(logs[0][f'part-{j}']),fmt(z1),fmt(z2),fmt(z1&z2),before,after])
        for m in range(x,y+1):
            start,f,t,src=targets[m]
            require(start==x and clock[f]==t and locate(t)==m and f not in stamps,'target')
            require(src==(''.join(s for s,L in zip('AB',(A,B)) if f in L[m]) or '-'),'source')
            zoom=''.join(s for s,L in zip('AB',logs) if f in L.get(f'zoom-{own[f]}',set()))
            route.append([m,x,t,f,src,own[f],zoom or '-'])
    require(len(route)==357 and len(set(r[0] for r in route))==357,'route')
    print('19 scenes, 356 cues, locator source',dict(Counter(r[4] for r in route[1:])))
    print('locator enlarged',dict(Counter(r[6] for r in route[1:])))
    print('anchors with no shared zoom', [r[4] for r in summary[1:] if r[8]=='-'])
    for f in [40103,40250,77772,140192,140193,204388,204635,238016,238183,238253,278590,282766,283407,283453,284301,284473,284689,285484,285659,285989,295880,298064,298168,298292,315625,335984,337747,358182,389222,389224]:
        print(f,clock[f],locate(clock[f]),origin.get(f,'journal'))
    for t in [1000000,1152000,4971000]:
        print('JPG nominal',t,locate(t),'possible cues over next second',[k for k,(lo,hi) in rows.items() if lo<t+1000 and hi>t])
    with zipfile.ZipFile(p) as z0,zipfile.ZipFile(q) as ze:
        def pic(n):
            return Image.open(io.BytesIO((z0 if '0' in origin[n] else ze).read(f'frames/f{n:08}.png'))).convert('RGB')
        geometry(pic,jpg)
    for file,rows in [('scenes.tsv',summary),('route.tsv',route)]:
        path=here/file
        data=serial(rows).encode()
        if sys.argv[5:]==['--generate']:path.write_bytes(data)
        require(path.read_bytes()==data,file)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[4]))
