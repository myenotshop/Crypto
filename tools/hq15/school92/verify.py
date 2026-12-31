"""Recheck isolated instructor evidence. Never produces market labels or learner keys."""
import sys,io,hashlib,zipfile
from pathlib import Path
from PIL import Image
import numpy as np
base=Path(__file__).resolve().parent
sys.path[:0]=[str(base.parent/name) for name in ('school81','gaps52')]
from audit import require,sha,fixed,packs,serial
from gaps import parse

def trace(stamps,clock,src,audio):
    fixed('../school92/first.md','636b0ab2d41c2ff0619bf0cd0ca1c084af303c52cc16170cf4b29882b1d86300')
    raw=(src/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','captions')
    with audio.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
    speech=parse(raw)
    addresses=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    links=fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]
    moves=[(1695,1698,'49,61,63','LH и роль возможного BOS'),(1699,1701,'51,63','если максимумы начнут обновляться'),
           (1702,1707,'50,52,58','минимумы ниже'),(1708,1710,'51,58','на рисунке растут оба ряда'),
           (1711,1714,'49,61,63','максимум и условный слом вверх'),(1715,1715,'-','завершение ответа'),
           (1769,1772,'61,66','уровни'),(1773,1779,'61,63,66','отказ переименовать CONF'),
           (1780,1782,'61,64,69','отработка без определения порога')]
    out=[['SRT','начало','конец','заметка','ранее_84','сопоставить_92','смысл_группы','журнал_по_времени','все_PNG_внутри','ссылки_внутри_A','ссылки_внутри_B','ссылки_снаружи_без_повтора']]
    seen=set()
    for k,end,refs,topic in moves:
        for i in range(k,end+1):
            num,start,stop,note,cards=addresses[i-1].split('\t')
            l,h=int(start),int(stop)
            require(int(num)==i and i not in seen and (l,h)==(speech[i]['start_ms'],speech[i]['end_ms']),'address')
            seen.add(i)
            inside={n for n,t in clock.items() if l<=t<h}
            A=set();B=set();outside=set()
            for line in links:
                row,tag,s,pic,other=line.split('\t')
                if int(row)!=i:continue
                for col,images in enumerate((pic,other)):
                    for val in images.split(','):
                        if val=='-':continue
                        n=int(val)
                        require((n in stamps)==(col==0),'source')
                        require(tag==('до' if clock[n]<l else 'после' if clock[n]>=h else 'внутри'),'wrong interval')
                        if n not in inside:outside.add(n)
                        else:
                            if 'A' in s:A.add(n)
                            if 'B' in s:B.add(n)
            fmt=lambda ns:','.join(map(str,sorted(ns))) or '-'
            out.append([i,l,h,note,cards,refs,topic,len(inside),fmt(inside & stamps.keys()),fmt(A),fmt(B),fmt(outside)])
    require(seen==set(range(1695,1716))|set(range(1769,1783)),'coverage')
    require([v[0] for v in out[1:] if v[8]!="-"]==list(range(1706,1711)),"new frames")
    require([v[0] for v in out[1:] if v[9]==v[10]=="-"]==[1699,1714,1715],"review links")
    require(clock[308916]==5148600<speech[1709]['start_ms']<=clock[308933]==5148883,'pause')
    require(speech[1708]['end_ms']<=clock[308916] and clock[309723]<speech[1714]['start_ms'],'wrong side')
    print('captions, with any saved PNG, PNG count, no internal A or B link',len(seen),
          [v[0] for v in out[1:] if v[8]!='-'],sum(len(v[8].split(','))for v in out[1:] if v[8]!='-'),
          [v[0] for v in out[1:] if v[9]==v[10]=='-'])
    t=base/'trace.tsv'
    if sys.argv[6:]==['--generate']:t.write_bytes(serial(out).encode())
    require(t.read_bytes()==serial(out).encode(),'table')
    for n in (306817,307357,307818,308053,308916,308933,309481,309600,309682,309723,309852,319985,320500,321534,321598):
        i=next((i for i in seen if speech[i]['start_ms']<=clock[n]<speech[i]['end_ms']),None)
        print(n,clock[n],i or 'gap','PNG' if n in stamps else 'logs only')

def shapes(image):
    def masks(n):
        rgb=np.asarray(image(n),dtype=np.int16)
        r,g,b=rgb.transpose(2,0,1)
        return (r<169)&(abs(r-g)<25)&(abs(r-b)<25),(r>np.maximum(g,b)+55)&(g<80),(g>r+22)&(g>b+2)&(g>112)&(r>55),(r>g+29)&(r>b+23)&(r>155)&(g>70)
    def levels(mask,lines):
        for y,l,h in lines:
            require(mask[y,l:h].mean()>.93 and mask[y-3,l:h].mean()<.3,f'level {y}')
    def dot(mask,x,y):
        require(mask[y-15:y+16,x-15:x+16].sum()>180,f'point {x},{y}')
    def columns(t,x,y,lo,hi):
        require(t[y:y+hi,x].all() and t[y+lo:y+lo+68,x+2].all() and not t[y+hi,x],'last candle')
    # Earlier diagrams are a comparison, not new market examples.
    for n,step in [(129662,0),(129787,1),(129825,1),(129872,1),(129976,1),
                   (130081,2),(130195,2),(130308,3),(130337,4),(130401,4)]:
        _,ink,_,_=masks(n)
        hh1,hl1,hh2,hl2,arrow,lh1,lh2,ll1,ll2=[int(ink[y:v,x:u].sum()) for x,y,u,v in (
            (470,706,583,755),(568,903,768,950),(640,548,835,583),(730,748,884,790),
            (815,545,1035,795),(1650,502,1876,566),(1806,630,1950,704),
            (1552,676,1663,755),(1744,873,1848,914))]
        require((hh1>125,hl1>290,hh2>300,hl2>200,arrow>950,lh2>300)==
                (step>=3,step>=2,step>=3,step>=2,step==4,step>=1),'early stages')
        require(lh1>220 and ll1>410 and ll2>150,'descending diagram')
        print('early diagram',n,hh1,hl1,hh2,hl2,arrow,lh1,lh2,ll1,ll2)
    for n,stage in [(308402,0),(308476,1),(308592,2),(308599,2),(308668,3),(308764,4),(308822,4),(308933,5),(309031,6),(309136,7),(309141,7)]:
        t,ink,green,pink=masks(n)
        levels(t,[(420,715,890),(480,1331,1458),(510,481,630),(719,840,1100),(810,1200,1299)])
        require(np.array_equal(np.where(~t[817:934,1394])[0]+817,[862,863] if stage<3 else []),"last bar mask")
        require(np.array_equal(np.flatnonzero(~t[823:898,1396])+823,[862,863] if stage<3 else []),"body")
        require(not t[934,1394] and t[897:934,1394].all() and np.array_equal(np.flatnonzero(t[898:938,1396])+898,{308668:[900],308764:[917],308822:[921]}.get(n,[])),"last wick")
        if n in (308668,308764,308822):
            require(t[{308668:900,308764:917,308822:921}[n],1500:2200].sum()>200,"crosshair")
        for x,y in [(678,420),(1030,341),(810,719)]:dot(green,x,y)
        for x,y in [(1317,480),(1152,810)]:dot(pink,x,y)
        ll,last,down,bottom,up,guides,extra=[int(ink[y:v,x:u].sum())for x,y,u,v in (
            (1100,761,1249,867),(1275,839,1420,961),(1480,912,1760,1042),(1766,1030,2000,1120),
            (1670,125,2050,900),(1830,565,2010,576),(1820,657,1880,720))]
        require((ll>900,last>600,down>1100,bottom>950,bottom>400,up>950,guides>280,extra>80)==
                (stage<=3,stage<=2,stage<=2,stage==1,stage in (1,2),stage>=5,stage>=6,stage==7),str(n))
        print('annotation pixels',n,ll,last,down,bottom,up,guides,extra)
        if n==308933:
            for l,h,a,b,op,y in [(1500,1580,510,900,min,676),(1590,1635,510,900,max,771),
                                  (1692,1748,380,670,min,476),(1750,1808,400,690,max,571),(1809,1890,100,740,min,146)]:
                yy,xx=np.where(ink[a:b,l:h])
                require(op(yy)+a==y,'extremum')
                xs=xx[yy==y-a]+l
                print('stroke x-range and y',min(xs),max(xs),y)
            def bands(y):
                hits=set(np.where(ink[y,1665:1860])[0]+1665)
                return sorted(int(x)for x in hits if x-1 not in hits)
            require(not ink[480,1659:1699].any() and bands(480)==[1707,1718,1820] and bands(475)==[1822],'imaginary extension')
            print('intersections with projected rows y480 vs y475',bands(480),bands(475))
    for n,x,y,ys in [(311658,1640,713,[355,409,436,624,707,819]),(315625,1582,731,[373,426,454,642,724,837])]:
        t,ink,green,pink=masks(n)
        dx=x-1640
        levels(t,[(v,l+dx,h+dx)for v,(l,h)in zip(ys,[(1074,1283),(1592,1782),(896,1035),(1182,1408),(1458,1604),(504,731)])])
        columns(t,x,y,5,105)
        dot(pink,x-62,ys[1]);dot(pink,x-196,ys[4])
        print('later levels from top',n,ys,'last bar x, wick bottom',x,y+104)

def controls():
    # Logical controls. No definition of trend or BOS, no student grading.
    def mixed(h,l):return (h>0 or l>0,h<0 or l<0)
    require(mixed(420-341,719-810)==(True,True),'opposite directions')
    require(mixed(676-476,771-571)==(True,False),'both rising')
    require(mixed(0,0)==(False,False),'equality')
    print('PASS. Naive OR gives opposite directions at the same time. No rule inferred.')

if __name__=='__main__':
    p,q,root,src,audio=map(Path,sys.argv[1:6])
    stamps,origin,_,clock=packs(p,q)
    trace(stamps,clock,src,audio)
    with zipfile.ZipFile(p) as z0,zipfile.ZipFile(q) as z1:
        def image(n):
            require(n in stamps and stamps[n]==clock[n],'missing')
            z=z0 if '0' in origin[n] else z1
            return Image.open(io.BytesIO(z.read(f'frames/f{n:08}.png'))).convert('RGB')
        shapes(image)
    controls()
