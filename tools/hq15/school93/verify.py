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
    fixed('../school93/first.md','63e3f1236e7e88a500b858e8c4788fbf8b1b6eb1e00bb1902c4b4462528d50ee')
    raw=(src/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','captions')
    with audio.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
    speech=parse(raw)
    addresses=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    links=fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]
    moves=[(1723,1725,'-','отклик и пауза'),(1726,1737,'76,32,34','вопрос и настройка сетки'),
           (1738,1739,'49,61,63','повреждённая запись про LH и BOS'),
           (1740,1745,'48,50','вопрос про появление HL'),(1746,1750,'49,50,52,61','подписи в снижении до слома'),
           (1751,1753,'47,48,51','подписи в росте'),(1754,1755,'-','трудности'),
           (1756,1766,'-','ответы теста не приведены'),(1767,1768,'-','отклики, между ними речь вне SRT'),
           (1919,1929,'-','поиск вопроса'),(1930,1940,'48,50,61,62','влияние прежней HL на LL здесь')]
    out=[['SRT','начало','конец','заметка','ранее_84','сопоставить_93','смысл_группы','журнал_по_времени','все_PNG_внутри','ссылки_внутри_A','ссылки_внутри_B','ссылки_снаружи_без_повтора']]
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
    require(seen==set(range(1723,1769))|set(range(1919,1941)),'coverage')
    def inside(n,i):
        return speech[i]['start_ms']<=clock[n]<speech[i]['end_ms']
    require(inside(311658,1723) and inside(313546,1728) and inside(314034,1731) and inside(315625,1742),'menu')
    require(all(inside(n,1936) and n in stamps for n in (347284,347294)),'earlier HL')
    require(all(inside(n,1940) for n in (347836,347853)) and clock[347923]>speech[1940]['end_ms'],'HL circle')
    require(all(inside(n,1939) for n in [347731,347737]) and clock[347921]>speech[1940]['end_ms'],'HL')
    require((speech[1767]['end_ms'],speech[1768]['start_ms'])==(5324870,5326230),'audio gap')
    print('all sample timestamps in intervals',sum(v[7] for v in out[1:]))
    print('captions, with any saved PNG, PNG count, no internal A or B link',len(seen),
          [v[0] for v in out[1:] if v[8]!='-'],sum(len(v[8].split(','))for v in out[1:] if v[8]!='-'),
          [v[0] for v in out[1:] if v[9]==v[10]=='-'])
    t=base/'trace.tsv'
    if sys.argv[7:]==['--generate']:t.write_bytes(serial(out).encode())
    require(t.read_bytes()==serial(out).encode(),'table')
    for n in (311658,313405,313536,313546,313784,314034,314053,314542,314662,315625,317784,319534,
              347284,347294,347527,347731,347737,347836,347853,347921,347923,347940):
        i=next((i for i in seen if speech[i]['start_ms']<=clock[n]<speech[i]['end_ms']),None)
        print(n,clock[n],i or 'gap','PNG' if n in stamps else 'logs only')

levels=np.array([0,.5,.62,.705,.79,1])
def grid(name,rows,inverted,halfwidth=0.):
    y=np.array(rows)
    require(len(y)==6 and y[-1]>y[0],str(name))
    fractions=(y-y[0])/(y[-1]-y[0])
    expected=1-levels[::-1] if inverted else levels
    wrong=1-expected[::-1]
    require(np.all(abs(fractions-expected)*(y[-1]-y[0])<=1.1+halfwidth),'geometry')
    require(max(abs(fractions-wrong))>.20 and wrong.min()==0 and .5 in wrong,'inversion')
    print(name,'rows',list(map(float,rows)),'top',int(inverted),'wrong orientation rejected')

def shapes(image):
    for n,lo,hi,stop in [(67436,732,746,1170),(265783,1394,1424,1030),(315625,1730,1797,1030)]:
        r,g,b=np.asarray(image(n),dtype=np.int16).transpose(2,0,1)
        rows=np.flatnonzero((g[200:stop,lo:hi]<165).mean(axis=1)>.95)+200
        grid(n,rows,n==315625)
        if n==315625:continue
        if n==67436:
            red=(r>np.maximum(g,b)+55)&(g<80)
            low=np.flatnonzero(red[:1200,653:732].any(axis=1)).max()
        else:
            low=460+np.flatnonzero(g[460:650,1170]<141).max()
        print(n,'visible low y',low,'depth %',round(100*(low-rows[0])/(rows[-1]-rows[0]),2))
        require(low==(859 if n==67436 else 546),'depth')
    for n in [347284,347294,347527,347731,347737,347921]:
        r,g,b=np.asarray(image(n).crop((640,576,1100,800)),dtype=np.int16).transpose(2,0,1)
        blue=(b>r+60)&(b>g+35)
        a=int(blue[111:140,75:102].sum())
        c=int(blue[111:140,390:416].sum())
        red=int(((r>g+55)&(r>b+55))[:,:200].sum())
        print(n,'blue handles L/R, red pixels near HL',a,c,red)
        selected=n in (347731,347737)
        require((min(a,c)>10 if selected else max(a,c)<=10) and (red>500)==(n==347921),'HL')

def written(path):
    require(sha(path.read_bytes())=='6b40484a95b4f38e262d7e2e93d8301f0b113fd010c48b06028e1335a87ffee6','SUI')
    g=np.asarray(Image.open(path).convert('RGB'))[:,:,1]
    yy=np.flatnonzero(g[80:500,1096:1116].mean(axis=1)<175)+80
    bands=np.split(yy,np.flatnonzero(np.diff(yy)>1)+1)
    # Two-pixel antialiased rows: measure distance to the band, not its centre.
    require(all(1<=len(a)<=2 for a in bands),'stroke')
    grid('SUI',[a.mean() for a in bands],False,np.array([np.ptp(a)/2 for a in bands]))
    values=np.array([5.3677,4.4299,4.2049,4.0454,3.8860,3.4922])
    error=max(abs(values-(values[0]+levels*(values[-1]-values[0]))))
    require(error<.0001,'prices')
    print('SUI max residual against printed endpoints',round(error,8))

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
    written(Path(sys.argv[6]))
