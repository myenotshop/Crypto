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
    fixed('../school96/first.md','1363b037d328d4146f40fdb171ccc82e75f47cc7c7af66f38ee45772b2666af2')
    raw=(src/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','captions')
    with audio.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
    speech=parse(raw)
    addresses=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    links=fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]
    moves=[
        (1941,1942,'22','переход, направление без нового события'),
        (1943,1944,'57,65','вопрос о вероятности'),(1945,1949,'30,65','качественный ответ'),
        (1950,1953,'64,65','повтор вопроса о прежнем направлении'),
        (1954,1958,'23,25,29,65','пример сопутствующих факторов'),
        (1959,1964,'-','обращение к слушателям'),(1965,1968,'55,71','общая оговорка'),
        (1969,1972,'-','пример зрителя с одним FVG'),(1973,1976,'54,55','недостаточно, примеры'),
        (1977,1981,'21,22,55','тренд как один фактор'),(1982,1985,'-','личная сессия'),
        (1986,1989,'29','личная зона'),(1990,1995,'-','гипотетический выбор другого человека'),
        (1996,1997,'-','перечисление чисел'),(1998,2003,'30,65','оценка направления без цифры'),
        (2004,2013,'-','вопрос об интерфейсе без точного решения'),
        (2014,2016,'-','копирование и переход к тесту')]
    out=[['SRT','начало','конец','заметка','ранее_84','сопоставить_96','смысл_группы','журнал_по_времени','все_PNG_внутри','ссылки_внутри_A','ссылки_внутри_B','ссылки_снаружи_без_повтора']]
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
    require(seen==set(range(1941,2017)),'coverage')
    def cue(n):
        return next((k for k in sorted(speech) if speech[k]['start_ms']<=clock[n]<speech[k]['end_ms']),'-')
    whole={n for n in stamps if speech[1941]['start_ms']<=clock[n]<speech[2016]['end_ms']}
    require(whole=={355447,358182} and cue(355447)==1984 and cue(358182)==2002,'PNG inventory')
    for n,j in [(355447,1985),(358182,2003)]:
        lag=speech[j]['start_ms']-clock[n]
        require(lag in (523,420) and clock[n]<speech[j-1]['end_ms'],'early frame')
        print(n,'before',j,lag,'ms, in',cue(n))
    for n,j in [(352925,'-'),(354315,1977),(355274,1983),(357952,2001)]:
        require(cue(n)==cue(n-1)==j and 16<=clock[n]-clock[n-1]<=17,'journal switch')
        print('journal transition',n-1,n,clock[n-1],clock[n],j)
    require(speech[1969]['start_ms']-clock[352925]==57,'transition before speech')
    require(cue(353411)==1972 and cue(353577)==1973 and cue(353931)==1975,'example')
    require(cue(355878)==1988 and cue(356572)==1992 and cue(356750)==1993,'different annotations')
    require(cue(359530)==cue(359620)=='-' and cue(359573)==2011,'menu')
    require(speech[1973]['text']=='Цього мало.' and '3, 4, 5' in speech[1997]['text'],'limits')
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
    require(whole<=set(ids) and {int(row[3]) for row in rows[1:]}==set(range(330,341)),'coverage in both directions')
    require(ids==sorted(set(ids),key=clock.get),'order')
    labels=[]
    for j in range(333,339):
        for s,log in logs.items():
            for kind in ['part','zoom']:
                item=log[f'{kind}-{j}']
                label=item['reply']['observations'].lower()
                if 'ifvg' in label: labels.append((j,s,kind))
    print('ifvg in observations',labels)
    require(len(labels)==11 and all(v[2]=='zoom' for v in labels) and (336,'A','zoom') not in labels,'legend')
    require(355447 in logs['B']['zoom-336']['images'] and 355447 not in logs['A']['zoom-336']['images'],'asymmetric samples')
    # Same annotation measured from two different baselines in the records.
    from decimal import Decimal as D
    def cited(side,j,value):
        obs=logs[side][f'zoom-{j}']['reply']['observations'].replace(' ','').replace(',', '.')
        require(value in obs,('number missing',side,j,value))
        return D(value)
    entry=cited('A',333,'86739.58')
    targets=[cited('A',333,'87967.22'),cited('A',334,'88958.84')]
    start=cited('A',333,'85511.94')
    middle=cited('B',333,'85840.20')
    finish=cited('A',333,'85746.76')
    require(finish==cited('B',333,'85746.76')==cited('A',334,'85746.76'),'same endpoint')
    require(start<finish<middle<entry,'two comparisons')
    ratios=[round((targets[k]-entry)/(entry-price),2) for k,price in [(0,start),(0,middle),(0,finish),(1,finish)]]
    require(ratios==list(map(D,['1','1.36','1.24','2.24'])),'annotation arithmetic')
    print('journal only, offsets from two baselines',finish-start,finish-middle,'ratios',*ratios)
    emit("events.tsv",rows)
    print('unique scene timestamps, in gaps, PNG',len(ids),sum(cue(n)=='-' for n in ids),len(set(ids)&stamps.keys()))
def emit(name,rows):
    t=base/name
    data=serial(rows).encode()
    if sys.argv[6:]==['--generate']:t.write_bytes(data)
    require(t.read_bytes()==data,name)


def shapes(image):
    # Source-specific checks of active buttons and annotation. No generic OCR.
    h,d=[np.asarray(image(n),dtype=int) for n in (355447,358182)]
    def buttons(a):
        return tuple(a[57,[366,440],0])
    require(buttons(h)==(60,15) and buttons(d)==(15,60),'interval')
    zone=np.flatnonzero(h[780:1001,1300,0]<230)+780
    require((zone.min(),zone.max())==(846,941),'zone')
    strip=h[780:1001,1100:1420]
    mid=np.flatnonzero(((strip[:,:,0]-strip[:,:,1])>30).sum(axis=1)>125)+780
    require(mid.tolist()==[894,895],'horizontal dash')
    crop=h[600:1000,1503:1618]
    y,x=np.where((crop[:,:,0]-crop[:,:,1]>45)&(crop[:,:,0]-crop[:,:,2]>45))
    y+=600
    bottom=int(y.max())
    tip=x[y==bottom]
    require(bottom==867 and (tip.min(),tip.max())==(57,60),'projection')
    require(len(set(x[y==837]))>=5 and x[y==837].min()<tip.min()<tip.max()<x[y==837].max(),'two arms')
    # Small dark dot, separation, then stem before the f. Do not infer semantics.
    prefix=h[889:899,1567:1572,0]<160
    require(prefix.any(axis=1).tolist()==[True,True,False]+[True]*7,'prefix')
    require(h[906,1300,0]<20 and 906>mid.max(),'cursor separate')
    print('zone rows',zone.min(),zone.max(),'turn',bottom,'middle',*mid,'guide',906)
    print('prefix before f',prefix.sum(axis=1).tolist())
    def matches(candidate):
        return zone.min()<candidate<mid.min() and (y==candidate).any() and not (y>candidate).any()
    require(matches(bottom),'visible end')
    for wrong in [846,894,895,906,941]:
        require(not matches(wrong),'bad substitution')
    print('PASS: five alternatives rejected for this illustration only')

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
