"""Teacher-side only. Separate the clock, the annotations and later corroboration."""
import sys, io, zipfile
from pathlib import Path
from collections import Counter,defaultdict
from bisect import bisect_right
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import packs,sha,fixed,serial,require
windows=[(1383,1388),(1416,1426),(1490,1498),(1506,1514),(1531,1539),(1555,1559)]
scope={k for lo,hi in windows for k in range(lo,hi+1)}

def measure(p,q,origin):
    files=[zipfile.ZipFile(path) for path in (p,q)]
    def image(n):
        require(n in origin,'absent PNG')
        return Image.open(io.BytesIO(files['0' not in origin[n]].read(f'frames/f{n:08}.png'))).convert('L')
    def bar(x,top,base,light):
        require(top<base and max(g.getpixel((x+2,y)) for y in (top,base))<137,f'edge {n} {x}')
        c=g.getpixel((x+2,(top+base)//2))
        require((214<=c<=230 if light else 140<=c<=170),f'fill {n} {x} {c}')
        return top if light else base
    def line(l,r,y):
        require(max(g.getpixel((x,y))for x in range(l,r+1))<148,'level')
    def wick(x,a,b):
        require(max(g.getpixel((x,y)) for y in range(a,b+1))<137,'wick')
        require(min(g.getpixel((x,y)) for y in (a-1,b+1))>=137,'tip')
    for n,xs,tops,bases,y in [(254482,[1382,1398,1413],[350,348,348],[629,350,409],509),
                              (270869,[1348,1359,1371],[235,235,286],[326,286,364],299)]:
        g=image(n)
        line(1250,1299,y)
        closes=[bar(x,a,b,i==0 or (n==254482 and i==1))for i,(x,a,b) in enumerate(zip(xs,tops,bases))]
        require([v<y for v in closes]==[True,True,n==254482],'3rd close')
        print('CONF',n,y,'closes y',closes)
    # x centres, y edges, second low, third low, line end, tick 60k, tick 56k.
    april=[(284689,[1252,1267,1283,1299,1314,1330],[348,348,363,363,429,477],[484,371,371,429,477,622],429,401,410,1235,478.5,624.5),
           (286805,[1140,1156,1171,1187,1203,1218],[300,300,315,315,381,431],[437,323,323,381,431,576],381,354,362,1124,431.5,578.5),
           (288011,[1125,1141,1157,1172,1188,1204],[316,316,331,331,398,447],[453,339,339,398,447,592],398,370,378,1109,448.5,595.5)]
    for n,xs,tops,bases,lo2,lo3,y,end,t60,t56 in april:
        g=image(n)
        line(800,end,y)
        require(g.getpixel((end+1,y))>=137,'CONF end')
        closes=[bar(x,a,b,i in (0,2))for i,(x,a,b)in enumerate(zip(xs,tops,bases))]
        wick(xs[1],bases[1],lo2)
        wick(xs[2],bases[2],lo3)
        require(tops[0]<y<bases[0] and bases[1]<y<lo2 and lo3<y and tops[3]<y<bases[3]<bases[4],'April')
        for center in (t60,t56):
            def ink(i):return min(g.getpixel((x,i)) for x in range(2425,2490))<145
            require(all(ink(i) for i in range(int(center)-4,int(center)+6)) and not ink(int(center)-5) and not ink(int(center)+6),'axis')
        y_est=t60-(60090.1-60000)*(t56-t60)/4000
        near=[i+13 for i,v in enumerate(closes) if abs(v-y_est)<=5]
        require(near==[17],'weekday candidate')
        # This is a diagnostic, not a rule for identifying a date by price.
        wrong=t60-(59911.2-60000)*(t56-t60)/4000
        require(3<abs(closes[4]-wrong)<=5 and abs(closes[4]-y_est)<3,'alias check')
        require(abs(closes[3]-y_est)>5,'swap with 16')
        for other in april:
            if n!=other[0]:
                require(abs(closes[4]-(other[-2]-90.1*(other[-1]-other[-2])/4000))>5,'wrong scale')
        print('59911.2 also passes 5px, delta',round(closes[4]-wrong,2),'16 and both foreign scales rejected')
        print('April',n,'CONF',y,'closes y',closes,'60090.1 estimated y',round(y_est,2),'residual px',round(closes[4]-y_est,2))
    for n,cols,peaks,expected in [
        (259555,[(1225,311,335,0),(1237,335,340,0),(1248,291,340,1),(1260,291,314,0)],[(1225,269,311),(1248,249,291)],(True,False,False)),
        (260623,[(1194,258,351,0),(1205,351,496,0),(1216,474,496,1),(1228,474,547,0)],[(1182,230,257),(1216,426,474)],(False,True,True)),
        (274288,[(1161,397,451,0),(1172,451,534,0),(1184,502,534,1),(1196,453,502,1),(1208,453,484,0)],[(1149,380,397),(1184,501,502),(1196,450,453)],(False,True,False))]:
        g=image(n)
        for x,a,b in peaks:wick(x,a,b)
        closes=[bar(*v)for v in cols]
        first,second,last=closes[0],closes[1],closes[-1]
        result=(min(a for _,a,_ in peaks[1:])<peaks[0][1],last>first,last>second)
        require(result==expected,'comparison')
        print(n,'new high, third closes below first, below second',result,closes)
    for n in [259400,274155,274214]:
        g=image(n)
        if n==259400:
            for v in [(1263,295,319,0),(1275,319,324,0),(1286,274,324,1)]:bar(*v)
            wick(1286,232,274)
            require(min(g.getpixel((x,300)) for x in range(1295,1302))>230,'later dark')
        elif n==274155:bar(1208,453,484,0)
        else:require(g.getpixel((1210,453))<137 and 140<=g.getpixel((1210,456))<170 and g.getpixel((1210,484))>240,'covered edge')
        print('separate state',n)
    ref=[(1303,803,821,859,937,0),(1318,664,678,859,869,1),(1334,622,641,678,705,1),
         (1349,583,641,646,682,0),(1365,633,646,694,737,0),(1380,533,542,694,712,1)]
    for n in (290045,290072,290073,290139,290172,290217,290236,290281,290293):
        g=image(n)
        used=ref[:5] if n<290073 else ref
        values=[]
        for x,a,b,c,d,light in used:
            values.append(bar(x,b,c,light))
            wick(x,a,b)
            wick(x,c,d)
        if n<290073:
            require(min(g.getpixel((x,y))for x in range(1375,1386) for y in range(533,694))>=230,'earlier state')
        print('LL',n,values)
    for f in files:f.close()

def main(p,q,root):
    stamps,origin,(A,B),clock=packs(p,q)
    fixed('../school88/first.md','3ef41a339b8da6e8469392cc6e47e8a5dd00ccdb4d26690e29cf54b55607a362')
    raw=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    rows={int(k):(int(lo),int(hi),note,cards)for k,lo,hi,note,cards in (s.split('\t')for s in raw)}
    require(list(rows)==list(range(1,2325)) and all(lo<hi and (k==1 or rows[k-1][1]<=lo)for k,(lo,hi,*_)in rows.items()),'intervals')
    starts=[lo for lo,*_ in rows.values()]
    def cue(t):
        k=bisect_right(starts,t)
        return k if k and t<rows[k][1] else '-'
    inside=defaultdict(set)
    for n,t in clock.items():inside[cue(t)].add(n)
    require(inside[1533]=={278055} and clock[278055]==4634250 and 278055 in A[1534]&B[1534] and 278055 not in A[1533]|B[1533],'speech vs image')
    require(not set(stamps)&{278055,281172,281344,281690} and cue(clock[281172])==1556,'missing PNG')
    fixed('../school88/followup.md','83161d013ee7ae26aa6bd7001aa763790d687e1171a061900af1ec906a65f132')
    require(stamps[290073]-stamps[290072]==17 and all(cue(stamps[n])==k for n,k in
        [(290045,1609),(290072,1609),(290073,1609),(290139,1609),(290172,1610),(290217,1610),(290236,1610),(290281,1611),(290293,1611)]),'adjacent')
    measure(p,q,origin)
    cols=['№','начало','конец','заметка','карты84','кадр','мс','реплика_по_часам','момент','ссылка','PNG']
    table=[cols]
    prior=Counter()
    for line in fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]:
        k,when,side,available,missing=line.split('\t')
        for field,png in [(available,True),(missing,False)]:
            for item in field.split(','):
                if item!='-':prior[int(k),int(item),when,side,png]+=1
    hits=Counter()
    for k in rows:
        lo,hi,note,cards=rows[k]
        names=inside[k]|A[k]|B[k]
        if k in scope and not names:table.append([k,lo,hi,note,cards]+['-']*6)
        for n in sorted(names):
            t=clock[n]
            position='до' if t<lo else 'после' if t>=hi else 'внутри'
            via=('A' if n in A[k] else '')+('B' if n in B[k] else '') or '-'
            require((cue(t)==k)==(position=='внутри') and (position=='внутри' or via!='-'),'position')
            if via!='-':prior[k,n,position,via,n in stamps]-=1
            hits[position,via]+=1
            if k in scope:table.append([k,lo,hi,note,cards,n,t,cue(t),position,via,origin.get(n,'-')])
    require(len(prior)==11277 and not any(prior.values()),'cross check 86')
    print('11277 references match 86 by cue, frame, position, side and availability')
    def validate(data):
        require({r[0]for r in data[1:]}==scope,'coverage')
        require(serial(data)==serial(table),'row changed')
    validate(table)
    def corrupt(k,n,column,v):
        tmp=[row[:] for row in table]
        target=next(row for row in tmp if row[0]==k and row[5]==n)
        if column is None:tmp.remove(target)
        else:target[column]=v
        try:validate(tmp)
        except ValueError:return
        raise AssertionError('unexpected pass')
    corrupt(1533,278055,None,None)
    corrupt(1533,278055,9,'AB')
    corrupt(1534,278055,7,1534)
    corrupt(1534,278055,10,'E')
    corrupt(1556,281172,5,284689)
    def early_png(k,n):
        return n in stamps and rows[k][0]<=stamps[n]<rows[k][1]
    require(early_png(1386,254482) and not early_png(1533,278055) and not any(early_png(k,n) for k in (1533,1534,1556,1557) for n in (284689,286805,288011)),'late state')
    print('5 altered records rejected, early PNG check passed')
    print('whole lesson, union of per-cue clock and references',sum(hits.values()),sorted(hits.items()),'between/outside captions',len(inside['-']))
    items=table[1:]
    print('focus',len(scope),'rows',len(items),'frames',len({r[5]for r in items if r[5]!='-'}),'PNGs',len({r[5]for r in items if r[10]!='-'}),Counter(r[8] for r in items))
    print('focus by relation',sorted(Counter((r[8],r[9]) for r in items).items()))
    for n in (278055,281172,281344,281690,284689,286805,288011):
        print(n,clock[n],cue(clock[n]),origin.get(n,'-'))
    out=here/'clock.tsv'
    if sys.argv[4:]==['--generate']:out.write_bytes(serial(table).encode())
    require(out.read_bytes()==serial(table).encode(),'stale table')
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))
