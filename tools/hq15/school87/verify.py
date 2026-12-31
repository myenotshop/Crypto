"""Index off-time links by their real timestamps and inspect fixed teaching cases."""
import sys, io, json, zipfile
from pathlib import Path
from collections import Counter
from itertools import groupby
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import packs,sha,fixed,serial,require

def intervals(y):
    return [(v[0],v[-1]) for flag,g in groupby(y,lambda i:i[1]<137) if flag and (v:=[pt[0] for pt in g])]
def body(g,x):
    return intervals([(y,g.getpixel((x,y))) for y in range(480,980)])
def cross(im,y=979):
    area=im.crop((80,y,2390,y+90))
    return [x for x in range(80,2390) if sum(area.getpixel((x-80,i))<145 for i in range(90))>=27]
def through(im,y=465):
    x=925
    while x<1400 and im.getpixel((x,y))<140:x+=1
    return x-1
def check_images(p,q,stamps,origin,cue):
    with zipfile.ZipFile(p)as z,zipfile.ZipFile(q)as ze:
        def im(n):
            require(n in stamps,'missing PNG')
            return Image.open(io.BytesIO((z if '0' in origin[n]else ze).read(f'frames/f{n:08}.png'))).convert('L')
        observations=[(365206,2047,1256),(365296,2047,1244),(365346,2047,1221),
          (365500,2048,1279),(365609,2048,1279),(365722,2049,1256),(365755,2049,1256),
          (365789,2049,1268),(365803,2050,1268),(366023,2051,1279),(366102,2051,1302),
          (366103,2051,1302),(366104,2052,1302),(366134,2052,1314),(366202,2053,1384)]
        for n,k,x in observations:
            require(cue(stamps[n])==k and cross(im(n))==[x],str(n))
            print('x',n,k,x)
        cols=[1221,1233,1244,1256,1268,1279,1291,1302]
        ref=[(496,520,718,973),(533,596,718,775),(539,596,701,822),(649,694,701,764),
             (667,694,783,896),(614,651,783,791),(619,651,665,725),(583,637,665,681)]
        for n in (366202,366301):
            g=im(n)
            for i,(x,(a,b,c,d)) in enumerate(zip(cols,ref)):
                spans=[(u,v)for u,v in body(g,x) if v-u>=2]
                require(spans==[(a,b),(c,d)],str((n,x,spans)))
                boundaries=[u for u,v in body(g,x-2)]
                require(b in boundaries and c in boundaries,'edges')
                pixel=g.getpixel((x+2,(b+c)//2))
                require((215<=pixel<=230 if i%2 else 145<=pixel<=165),'colour')
                print(n,x,a,b,c,d,pixel)
        require(ref[5][0]<ref[4][0] and ref[5][3]<ref[4][3] and ref[5][3]>ref[3][3],'separate bases')
        require(ref[7][0]<ref[6][0]<ref[7][3]<ref[6][3],'overlap')
        for n,k in [(274026,1509),(274155,1510),(274288,1511),(274376,1512),(274526,1513)]:
            end=through(im(n))
            print('CONF end',n,k,end)
            require(cue(stamps[n])==k and end==(1255 if k<=1511 else 1100),'CONF')
        for n,k in [(378500,2126),(378521,2126),(378590,2127)]:
            require(cue(stamps[n])==k and cross(im(n))==[],'vertical cursor')
        print('no detected dashed vertical in test strip for 378500, 378521, 378590')

def nums(ns):return ','.join(map(str,ns)) or '-'
def main(p,q,root):
    stamps,origin,(A,B),clock=packs(p,q)
    fixed('../school87/first.md','ed1c7075c117d5e05efaa8ce05936e879920432e26ca13eb2e5d2629f652023a')
    raw=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    rows={int(k):(int(lo),int(hi),note,cards)for k,lo,hi,note,cards in (s.split('\t')for s in raw)}
    prev={int(l.split('\t')[0]) for l in fixed('../school86/review.tsv','dcc398c834e42c436ceeb13ca4f13b16af32e4ea13b4f8c3d65978ad8b1b2d26')[1:] if l.split('\t')[1]=='вне'}
    parts=fixed('../school86/parts.tsv','e45601a9e5bd06da5e2a42892a676becf4c956f0c8b3a2dad6702446ad4caf35')[1:]
    def zoom(i):return {int(n)for row in parts for n in row.split('\t')[i].split(',')if n!='-'}
    za,zb=zoom(9),zoom(10)
    def cue(t):
        ids=[i for i,(lo,hi,*_)in rows.items() if lo<=t<hi]
        require(len(ids)<=1,'overlap')
        return ids[0] if ids else '-'
    check_images(p,q,stamps,origin,cue)
    cases=[['№','заметка','карточки','ближайший','дельта_мс','его_№','ссылки_до','начиная_с_конца','внутри_журнал','увел_A','увел_B']]
    seen=set();dists=[];classes=Counter();evidence=Counter()
    for k,(lo,hi,note,cards) in rows.items():
        linked=A[k]|B[k]
        if not linked or any(lo<=clock[n]<hi for n in linked):continue
        ns=sorted(n for n,t in clock.items() if lo<=t<hi)
        if any(n in stamps for n in ns):
            seen.add(k)
            continue
        def dt(n):
            t=clock[n]
            return t-lo if t<lo else t-hi
        pick=min(linked,key=lambda n:(abs(dt(n)),n))
        before=sorted(n for n in linked if clock[n]<lo)
        after=sorted(n for n in linked if clock[n]>=hi)
        require(len(before)+len(after)==len(linked) and ns,'partition')
        classes[('both' if before and after else 'before' if before else 'after')]+=1
        evidence[('both same' if set(ns)&za&zb else 'both different' if set(ns)&za and set(ns)&zb else 'A' if set(ns)&za else 'B' if set(ns)&zb else 'none')]+=1
        dists.append(abs(dt(pick)))
        cases.append([k,note,cards,pick,dt(pick),cue(clock[pick]),nums(before),nums(after),nums(ns),nums(sorted(set(ns)&za)),nums(sorted(set(ns)&zb))])
    require(len(cases)==131 and len(seen)==17 and seen==prev,'scope')
    require(all(t[4]==0 for t in cases[1:] if t[0]==1893),'end not inclusive')
    fn=here/'outside.tsv'
    data=serial(cases).encode()
    if sys.argv[4:]==['--generate']:fn.write_bytes(data)
    require(fn.read_bytes()==data,'changed table')
    print('outside',len(cases)-1,'previous',len(prev),classes,evidence)
    print('distance ms, zero, <=250, >=5000, maximum',dists.count(0),sum(d<=250 for d in dists),sum(d>=5000 for d in dists),max(dists))
    print('inside journal',sum(len(t[8].split(',')) for t in cases[1:]))
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))
