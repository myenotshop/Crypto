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
    fixed('../school97/first.md','260a5d52b5c4cf85a9178707ed812ef4d335861232d2783a934c40e168410d0e')
    raw=(src/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','captions')
    with audio.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
    speech=parse(raw)
    addresses=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    links=fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]

    moves=[
        (2017,2020,'9,23','вопрос при росте, подряд или в сумме'),
        (2021,2023,'9','переход к показу'),(2024,2028,'9,22,23','при падении вверх'),
        (2029,2031,'9,22,23','при росте вниз'),(2032,2035,'9,22,23','возврат к падению'),
        (2036,2040,'9,25,29','личный минимум на периоде тренда'),
        (2041,2043,'9','цвет относительно темы графика'),(2044,2044,'9','желательно выше'),
        (2045,2046,'9','падение и первая'),(2047,2047,'9','вторая ниже'),
        (2048,2049,'9','следующая выше'),(2050,2050,'9','явная отсылка к тёмной'),
        (2051,2053,'9','ещё пара, что значит вся выше'),
        (2054,2055,'9,23','фактор в пользу начала коррекции'),
        (2056,2058,'9','ориентир начинающим'),(2059,2068,'8,9,23','опыт, запил или импульс'),
        (2069,2079,'-','слушатели и тест'),(2080,2083,'-','зрители эфира'),
        (2084,2087,'64,69','вопрос про выход за уровень'),(2088,2091,'64,69','согласие для короткого перерыва'),
        (2092,2095,'-','клавиша на Mac'),(2096,2099,'-','чужое правило поглощения пяти'),
        (2100,2101,'-','возможность'),(2102,2106,'9','сравнение двух пересказов'),
        (2107,2116,'-','разговор о тесте'),(2117,2120,'9','вероятно чтение вопроса'),
        (2121,2125,'9,22,23','ответ о личном правиле'),
        (2126,2127,'9,22,23','направление требует уточнения'),(2128,2128,'-','переход')]
    out=[['SRT','начало','конец','заметка','ранее_84','сопоставить_97','смысл_группы','журнал_по_времени','все_PNG_внутри','ссылки_внутри_A','ссылки_внутри_B','ссылки_снаружи_без_повтора']]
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
    require(seen==set(range(2017,2129)),'coverage')
    def cue(n):
        return next((k for k in sorted(speech) if speech[k]['start_ms']<=clock[n]<speech[k]['end_ms']),'-')
    whole={n for n in stamps if speech[2017]['start_ms']<=clock[n]<speech[2128]['end_ms']}

    ids=sorted(whole)
    require(len(ids)==55 and ids[0]==363280 and ids[-1]==378700,'PNG inventory')
    require(not any(speech[2084]['start_ms']<=clock[n]<speech[2091]['end_ms'] for n in ids),'level question')
    require(speech[2121]['start_ms']-speech[2120]['end_ms']==2380,'gap')
    require('бажано' in speech[2044]['text'] and 'чорної' in speech[2050]['text'],'qualifiers')
    require([cue(i) for i in (365094,365153,365445,365866,366023)]==[2046,2046,'-',2050,2051],'timing')
    require([speech[k]['start_ms']-clock[n] for k,n in [(2047,365153),(2048,365445)]]==[717,870],'early samples')
    require(cue(259555)==1418 and cue(259627)==1419,'negative case')
    print('SRT, journal timestamps within cues, cues with PNG, PNG, PNG in gaps',
          len(seen),sum(v[7] for v in out[1:]),sum(v[8]!='-' for v in out[1:]),
          len(ids),[n for n in ids if cue(n)=='-'])
    emit('trace.tsv',out)
    import json,re
    with zipfile.ZipFile(sys.argv[2]) as z:
        logs={s:{v['label']:v for v in json.loads(z.read(f'notes/{s}.json'))} for s in 'AB'}
    rows=[['кадр','мс','№_или_пауза','часть','источник','A','B']]
    for j in range(340,356):
        part=set(logs['A'][f'part-{j}']['images'])
        require(part==set(logs['B'][f'part-{j}']['images']),'part')
        for n in sorted(part):
            if not speech[2017]['start_ms']<=clock[n]<speech[2128]['end_ms']:continue
            sides=[]
            for log in logs.values():
                marked=[]
                for kind in ('part','zoom'):
                    if f"{kind}-{j}" not in log:
                        require(log is logs["B"] and j==353 and kind=="zoom","missing journal")
                        continue
                    v=log[f'{kind}-{j}']
                    if n in v['images'] and re.search(rf'(?<![0-9]){n}(?![0-9])',v['reply']['observations']):
                        marked.append(kind)
                sides.append('+'.join(marked) or '-')
            if n in whole or sides!=['-','-']:
                rows.append([n,clock[n],cue(n),j,'PNG' if n in whole else 'журнал',*sides])
    numbers=[v[0] for v in rows[1:]]
    require(numbers==sorted(set(numbers)) and whole<=set(numbers),'mentions')
    print('saved references or PNG, of which gaps',len(numbers),sum(cue(n)=='-' for n in numbers))
    emit('mentions.tsv',rows)
    return ids,cue

def emit(name,rows):
    t=base/name
    data=serial(rows).encode()
    if sys.argv[6:]==['--generate']:t.write_bytes(data)
    require(t.read_bytes()==data,name)


def shapes(image,ids,cue,origin,clock):
    from itertools import combinations,groupby
    def bars(a,xs,i,j):
        result=[]
        for x in xs:
            groups=groupby(range(i,j),lambda y:a[y,x]<137)
            result.append(tuple(t for flag,g in groups if flag and len(v:=list(g))>=3 for t in (v[0],v[-1])))
        require(all(len(v)==4 for v in result),('bad contours',result))
        return result
    def gray(n):
        return np.asarray(image(n).convert('L'),dtype=np.int16)
    xs=[1221,1233,1244,1256,1268,1279,1291,1302]
    ys=[580,635,665,697,735,733,658,648]
    later=[1220,1231,1243,1255,1266,1278,1290,1301]
    ref=gray(372047)
    late=bars(ref,later,400,1060)
    may=bars(gray(366301),xs,400,1060)
    require(all(20<=x-y<=21 for a,b in zip(may,late) for x,y in zip(a,b)),'translation')
    rows=[['кадр','мс','№_или_пауза','архив','тела_слева','вертикаль_x','красное_пикс','макс_разница_L_с_372047','пикс_разница_более_9']]
    transitions=[];prior=None;directions={};red={};diff={}
    for n in ids:
        im=image(n)
        a=np.asarray(im.convert('L'),dtype=np.int16)
        pattern=cursor=ink=delta=count='-'
        if n>=364896:
            L=n>=372047
            def fill(x,y):
                u=np.median(a[y-1:y+2,x-2:x+3])
                if 145<=u<=165:return 'Т'
                if 215<=u<=230:return 'С'
                require(231<=u<=242,('unexpected',n,x,y,u))
                return '.'
            if n!=366896:  # Red annotation overlaps one sample.
                pattern=''.join(fill(x,y-21*L) for x,y in zip(later if L else xs,ys))
                if prior!=pattern:transitions.append((n,pattern))
                prior=pattern
            if n<=366318:
                line=np.flatnonzero((a[987:1065,80:2389]<150).sum(axis=0)>20)+80
                require(len(line)<=1,'vertical')
                if len(line):cursor=directions[n]=int(line[0])
            crop=np.asarray(im.crop((1130,470,1420,1040)),dtype=np.int16)
            ink=red[n]=int((crop[:,:,0]-crop[:,:,1]>50).sum())
            if L:
                d=abs(a-ref)[407:975,1130:1350]
                delta=int(d.max());count=int((d>9).sum())
                diff[n]=count
                require(bars(a,later,400,1060)==late and not ink,'late contour or ink')
        rows.append([n,clock[n],cue(n),origin[n],pattern,cursor,ink,delta,count])
    require(transitions==[(364896,'Т.......'),(365094,'ТСТ.....'),(365153,'ТСТС....'),
                          (365445,'ТСТСТС..'),(365866,'ТСТСТСТ.'),(366023,'ТСТСТСТС')],transitions)
    require([directions[i] for i in (365153,365206,365500,365755,365789,365803,366023,366102,366104)]==
            [1291,1256,1279,1256,1268,1268,1279,1302,1302],'crosshair')
    require({i for i in red if red[i]}=={366367,366368,366395,366896},'drawing')
    require(len(diff)==19 and max(diff.values())==178,'late samples')
    print('observed states',transitions)
    print('May',may,'later',late)
    print('late same contours, L changes >9 in crop',len(diff),{i:v for i,v in diff.items() if v})
    emit('screens.tsv',rows)
    # Enumerate possible triples under each deliberately distinct comparator.
    light=may[1::2];dark=may[::2]
    def rising(k):
        return [''.join(str(i+1) for i in comb) for comb in combinations(range(4),3)
                if all(light[i][k]>light[j][k] for i,j in zip(comb,comb[1:]))]
    trios=[rising(k) for k in range(4)]
    print('May strict rising high, upper, lower, low',trios)
    require(trios==[['234'],['234'],['124'],['124']],'metric ambiguity')
    require([i+1 for i,(s,t) in enumerate(zip(light,dark)) if s[1]<t[1]]==[3,4],'tops')
    require(all(s[1]<t[2]==s[2] and s[3]>t[0] for s,t in zip(light,dark)),'neighbors')
    require([v[1] for v in light[:-1]]==[v[1] for v in dark[1:]],'upper edge alias')
    require([i+1 for i in range(1,4) if light[i][1]<light[i-1][1]]==[3,4],'light comparisons')
    print('same reference heights for 2,3,4:',[v[1] for v in dark[1:]])
    feb=bars(gray(260623),[1194,1205,1216,1228],200,660)
    neg=bars(gray(259555),[1225,1237,1248,1260,1271],190,465)
    for n,expected in [(264046,2),(264094,3)]:
        rgb=np.asarray(image(n),dtype=np.int16)[200:611,1140:1320]
        mask=(rgb[:,:,0]-rgb[:,:,1:].max(axis=2)>40).any(axis=1)
        bands=[(v[0]+200,v[-1]+200) for flag,g in groupby(range(len(mask)),lambda i:mask[i])
               if flag and (v:=list(g))]
        require(bands==[(345,349),(466,477),(554,557)][:expected],'Feb marks')
    print('Feb accepted and nearby rejected',feb,neg)
    for group,ok in [(feb,True),(neg,False)]:
        a,b,c,d=group[:4]
        require((a[2]<b[2]<d[2])==ok and (b[3]<d[3])!=ok,'body or wick')
        require((c[0]<a[0])!=ok,'intervening high')
    print('PASS: distinct tests, no universal count inferred')

if __name__=='__main__':
    p,q,root,src,audio=map(Path,sys.argv[1:6])
    stamps,origin,_,clock=packs(p,q)
    ids,cue=trace(stamps,clock,src,audio)
    with zipfile.ZipFile(p) as z0,zipfile.ZipFile(q) as z1:
        def image(n):
            require(n in stamps and stamps[n]==clock[n],'missing')
            z=z0 if '0' in origin[n] else z1
            return Image.open(io.BytesIO(z.read(f'frames/f{n:08}.png'))).convert('RGB')
        shapes(image,ids,cue,origin,clock)
