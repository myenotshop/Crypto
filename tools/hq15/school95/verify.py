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
    fixed('../school95/first.md','b197281f468221f2ab1d055469a4d38c7ad52abaf68a5b57013b1cb242ac07e1')
    raw=(src/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','captions')
    with audio.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
    speech=parse(raw)
    addresses=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    links=fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]
    moves=[
        (744,748,'28,47,67','опора верхней границы'),(749,750,'28,47,64','если нет тени'),
        (751,752,'-','выравнивание и оформление'),(753,756,'64,67,69','продолжение в этом примере'),
        (996,1002,'21,25,27,29','старший контекст и поиск ниже'),
        (1003,1008,'25,26,29','синхронизация, локальная иллюстрация'),
        (1009,1012,'15,25,29,61','названия и отложенные детали'),
        (1013,1024,'21,22,25,26,29','зависимость направления от периода'),
        (1833,1838,'15,61','отрицание тождества'),(1839,1844,'15,23,57,61','ранняя перемена и слом'),
        (1845,1849,'-','отдельная тема'),(1850,1854,'50,56,71','вопрос, вход не разбирается'),
        (1855,1858,'-','вопрос о подписи'),(1859,1865,'-','два направления выравнивания текста'),
        (1866,1867,'-','уроки о сессиях'),(1868,1872,'28,46,64','вопрос и фрагментарный ответ'),
        (1873,1875,'28,46,50,59','нижний край'),(1876,1880,'28,46,47,49,59','верхние точки'),
        (1881,1887,'-','линия тренда'),(1888,1895,'-','наведение и привязка'),
        (1896,1901,'-','первая точка'),(1902,1910,'-','направление и выравнивание отрезка'),
        (1911,1918,'-','отзыв, без показа тестирования')]
    out=[['SRT','начало','конец','заметка','ранее_84','сопоставить_95','смысл_группы','журнал_по_времени','все_PNG_внутри','ссылки_внутри_A','ссылки_внутри_B','ссылки_снаружи_без_повтора']]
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
    require(seen==set(range(744,757))|set(range(996,1025))|set(range(1833,1919)),'coverage')
    def cue(n):
        return next((k for k in sorted(speech) if speech[k]['start_ms']<=clock[n]<speech[k]['end_ms']),'-')
    whole={n for n in stamps if any(speech[i]['start_ms']<=clock[n]<speech[j]['end_ms'] for i,j in [(744,756),(996,1024),(1833,1918)])}
    require(whole=={341091} and cue(341091)==1898,'PNG inventory')
    require(cue(341031)==1897 and cue(340951)==1896,'first handle')
    require(cue(336367)==1864 and cue(339378)==1885,'timing')
    require(cue(332887)==1841 and cue(191874)==1010,'separate examples')
    require(speech[1009]['text'].lower().count('shift')==1 and
            'shift' in speech[1904]['text'].lower(),'two meanings')
    for key,subset in [('744-756',range(744,757)),('996-1024',range(996,1025)),('1833-1918',range(1833,1919))]:
        print(key, 'SRT / journal timestamps within speech',len(subset),sum(v[7] for v in out[1:] if v[0] in subset))
    print('SRT, timestamps inside, SRT with PNG, SRT without internal links',
          len(seen),sum(v[7] for v in out[1:]),[v[0] for v in out[1:] if v[8]!='-'],
          [v[0] for v in out[1:] if v[9]==v[10]=='-'])
    emit('trace.tsv',out)
    # Match recorded references at two scales. A mention is not independent verification.
    import json,re
    with zipfile.ZipFile(sys.argv[2]) as z:
        logs={s:{v['label']:v for v in json.loads(z.read(f'notes/{s}.json'))} for s in 'AB'}
    rows=[['кадр','мс','№_или_пауза','часть','носитель','A_упоминание','B_упоминание','сцена']]
    for line in (base/'events.txt').read_text().splitlines():
        num,x,note=line.split(' ',2)
        n=int(x)
        sides=[]
        for side in logs.values():
            marks=[]
            for kind in ('part','zoom'):
                item=side[kind+'-'+num]
                if n in item['images'] and re.search(rf'(?<!\d){n}(?!\d)',item['reply']['observations']):
                    marks.append(kind)
            sides.append('+'.join(marks) or '-')
        require(sides!=['-','-'],f'no direct journal reference {num} {n}')
        rows.append([n,clock[n],cue(n),num,'PNG' if n in stamps else 'журнал',*sides,note])
    ids=[v[0] for v in rows[1:]]
    require(whole<=set(ids) and {int(row[3]) for row in rows[1:]}==set(range(104,108))|set(range(156,159))|set(range(317,330)),'coverage in both directions')
    require(ids==sorted(set(ids),key=clock.get),'order')
    require(cue(346799)==1933 and cue(346799) not in seen,"later reference")
    require(cue(191748)==cue(192017)=="-" and cue(340566)=="-","gap is not narration")
    emit("events.tsv",rows)
    print('unique scene timestamps, in gaps, PNG',len(ids),sum(cue(n)=='-' for n in ids),len(set(ids)&stamps.keys()))
def emit(name,rows):
    t=base/name
    data=serial(rows).encode()
    if sys.argv[6:]==['--generate']:t.write_bytes(data)
    require(t.read_bytes()==data,name)


def measure(image,n,xs,ll,bounds):
    # x coordinates: May 13 (earlier long wick), 15, 16, 17. y is positive down.
    r,g,b=np.array(image(n),dtype=np.int16).transpose(2,0,1)
    lo,hi=bounds
    def extent(x,body):
        region=g[lo:hi,x-2:x+3]
        pixels=np.flatnonzero((region<185).sum(axis=1)>=(4 if body else 1))+lo
        spans=[a for a in np.split(pixels,np.flatnonzero(np.diff(pixels)>1)+1) if len(a)>3]
        largest=max(spans,key=len) if body else spans[-1]
        return int(largest.min()),int(largest.max())
    bodies=[extent(x,True) for x in xs[1:]]
    require(bodies[0][1]==bodies[1][0] and bodies[1][1]==bodies[2][0],'body edges')
    scale=[bodies[0][0],*[end for _,end in bodies],*[extent(x,False)[1] for x in xs[:-1]]]
    conf=np.flatnonzero((g[300:860,ll+25:xs[0]-36]<170).mean(axis=1)>.92)+300
    require(len(conf)==1,'old CONF')
    x=xs[-1]
    if n==341091:
        mask=(b>r+80)&(b>g+60)
        yy,xx=np.where(mask[720:803,1350:1420])
        point=720+(yy.min()+yy.max())/2
        require(abs(1350+(xx.min()+xx.max())/2-x)<=1,'marker x')
        margin=g[910:960,1360:1400]
        cy=np.flatnonzero((margin<55).sum(axis=1)>18)+910
        cx=np.flatnonzero((margin<55).sum(axis=0)>17)+1360
        require(cy.tolist()==[936,937] and cx.tolist()==[1381,1382],'pointer')
        pointer=cy.mean()
        print('pointer',cx.mean(),pointer,'marker',x,point,'body floor',scale[3])
        require(scale[3]<point<pointer and point==756.5 and (g[659:748,x]<185).all(),'alignment')
    else:
        point=extent(x,False)[1]
        if n==347731:
            require((g[429,1300:1500]<165).all(),'LH line')
    dark=int((g[int(np.ceil(point)),x+12:x+152]<165).sum())
    print(n,'scale landmarks',*scale,'CONF',conf[0],'wick or marker',point,'right ink /140',dark)
    require(dark=={315625:0,341091:47,347731:140}[n],'before, guide, solid line')
    return np.array(scale),point,int(conf[0])

def shapes(image):
    src,y,conf=measure(image,341091,[1216,1300,1342,1384],460,(205,780))
    for n,xs,ll,limits in [(315625,[1546,1564,1573,1582],1386,(620,860)),
                            (347731,[1298,1321,1332,1344],1088,(690,970))]:
        dest,actual,other=measure(image,n,xs,ll,limits)
        fit=np.polyfit(src,dest,1)
        residual=max(abs(np.polyval(fit,src)-dest))
        estimate=np.polyval(fit,y)
        print('map to',n,'max fit residual',round(residual,3),'projected marker',round(estimate,3),
              'observed y',actual,'difference',round(abs(estimate-actual),3))
        require(residual<1 and abs(np.polyval(fit,conf)-other)<1 and abs(estimate-actual)<1.5,'mapping')
        # Exclude a single influential landmark as the reason for a match.
        for j in range(len(src)):
            reduced=np.polyfit(np.delete(src,j),np.delete(dest,j),1)
            require(abs(np.polyval(reduced,y)-actual)<2,'unstable match')
        for wrong in (src[3],src[-1],conf,936.5):
            require(abs(np.polyval(fit,wrong)-actual)>25,'confounded anchor')
    print('PASS: 14 omissions, 8 wrong anchors. Historical chart, no signals or candle rules generated.')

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
