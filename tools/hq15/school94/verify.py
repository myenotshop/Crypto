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
    fixed('../school94/first.md','92ff1d5ebf3bc1b7279ab286c1b1a489ab1806746f4bf78df65b919401490ea0')
    raw=(src/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','captions')
    with audio.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
    speech=parse(raw)
    addresses=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    links=fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]
    moves=[(1783,1789,'16,48,51,62,64','вопрос и признание исключения'),
           (1790,1795,'-','смена области и выбор рисунка'),(1796,1799,'47','вершина и маркер'),
           (1800,1800,'48','первая впадина, исправление на стыке с 1801'),
           (1801,1802,'17,47,66,67','первое продолжение'),(1803,1804,'48,62','уровень возможного слома'),
           (1805,1806,'48,51','первый вариант и замена'),(1807,1808,'16,48,62,64','пример выноса тенью и роста'),
           (1809,1812,'48,50,51','формулировка вопроса на схеме'),
           (1813,1814,'17,47,66,67','вторая вершина и продолжение'),
           (1815,1819,'48,50,51','минимум ниже предыдущего в роли HL'),
           (1820,1824,'16,48,51,62,64,69','отрицание закрепления и направление'),
           (1825,1829,'53,54','предположение о боковике, отдельная тема'),
           (1830,1832,'-','оценка, спорное окончание и похвала вопроса')]
    out=[['SRT','начало','конец','заметка','ранее_84','сопоставить_94','смысл_группы','журнал_по_времени','все_PNG_внутри','ссылки_внутри_A','ссылки_внутри_B','ссылки_снаружи_без_повтора']]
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
    require(seen==set(range(1783,1833)),'coverage')
    def cue(n):
        return next((k for k in sorted(seen) if speech[k]['start_ms']<=clock[n]<speech[k]['end_ms']),'-')
    require({n for n in stamps if cue(n)!='-'}=={327601,328255,328660},'PNG inventory')
    whole={n for n in stamps if speech[1783]['start_ms']<=clock[n]<speech[1832]['end_ms']}
    require(whole=={327601,327853,327962,328255,328660},'all PNGs including silent intervals')
    require([cue(n) for n in (327601,328255,328660,331494)]==[1803,1806,1808,1830],'address')
    require([cue(n) for n in (326141,326414,326629,326647)]==[1800,'-','-',1801],'edit')
    require(speech[1800]['end_ms']<clock[326414]<clock[326629]<speech[1801]['start_ms'],'SRT gap')
    require(all(cue(n)=='-' for n in (329379,329386,329608,329681,329691)),'retrospective labels')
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
    require(whole<=set(ids) and {int(row[3]) for row in rows[1:]}==set(range(304,318)),'coverage in both directions')
    require(ids==sorted(set(ids),key=clock.get),'order')
    emit('events.tsv',rows)
    print('unique scene timestamps, in gaps, PNG',len(ids),sum(cue(n)=='-' for n in ids),len(set(ids)&stamps.keys()))
    # Reject an earlier completed sketch used to fill in the later sketch, and future references.
    def consistent(cross,high,label,cut):
        # Scene roles read by reviewers, not candle events. A text overlay and a hand-drawn
        # level cannot stand in for an observed movement.
        roles=[{328439,328538,328660},{328959,329244},{329379,329386,329902}]
        seq=(cross,high,label)
        return (all(n in accepted and n in ids for n,accepted in zip(seq,roles))
                and clock[328286]<clock[cross]<clock[high]<clock[label]<=clock[cut])
    require(consistent(328439,328959,329379,329379) and
            consistent(328660,329244,329902,330582),'order of reports')
    for bad in [(328439,328255,329379,329379),(328439,328959,329379,328660),
                (328439,329691,329902,329902),(328439,328959,329379,329272),
                (328439,328710,329379,329379),(328439,328959,329272,329379)]:
        require(not consistent(*bad),'incorrect composition')
    print('6 adverse combinations rejected. Not a market classifier.')

def emit(name,rows):
    t=base/name
    data=serial(rows).encode()
    if sys.argv[6:]==['--generate']:t.write_bytes(data)
    require(t.read_bytes()==data,name)

def shapes(image):
    first={}
    for n in (327601,327853,327962,328255,328660):
        r,g,b=np.array(image(n),dtype=np.int16).transpose(2,0,1)
        if n in (327601,327853,327962):
            dialog=(g[445:900,1080:1420]<65).mean()
            letters=(g[821:841,1090:1135]<122).sum()
            print(n,'dialog dark fraction, label region dark count',round(dialog,3),letters)
            require((dialog>.9)==(n==327853),'text dialog')
            if n==327853:continue
            require((letters>25)==(n==327962),'label region before / after')
            if n==327962:continue
        rows=np.flatnonzero(g[750:850,930:1090].mean(axis=1)<150)+750
        require(rows.tolist()==[810],'lower horizontal')
        if n==327601:
            mask=(b>r+65)&(b>g+40)
            counts=[int(mask[797:824,x-12:x+13].sum()) for x in [886,1134]]
            require(min(counts)>20,'both control points')
            print(n,'blue handles',counts)
            continue
        end=940+np.flatnonzero((g[810,940:1270]<180)&(g[810,940:1270]==r[810,940:1270])).max()
        upper=np.flatnonzero(g[400:590,785:900].mean(axis=1)<150)+400
        require(upper.tolist()==[539],'upper horizontal')
        require(end==(1127 if n==328255 else 1261),'horizontal end')
        for delta in (45,60):
            ink=(r>np.maximum(g,b)+delta)&(g<150)
            if n==328255:
                first[delta]=ink
            else:
                for left,right in [(990,1035),(1045,1100)]:
                    old=first[delta][282:930,left:right]
                    new=ink[282:930,left:right]
                    overlap=(old & new).sum()
                    print('x interval, previous and current ink, overlap',left,right,old.sum(),new.sum(),overlap)
                    require(min(old.sum(),new.sum())>150,'empty crop')
                    if left==990:
                        require(overlap>.95*min(old.sum(),new.sum()),'approach shifted')
                    else:
                        require(overlap==0,'same initial descent')
                spans=[]
                for mask in (first[delta],ink):
                    pixels=np.flatnonzero(mask[280:915,1060])+280
                    spans.append((int(pixels.min()),int(pixels.max())))
                require(spans[0][1]<spans[1][0]-20,'same descent')
                print('x1060 y spans',spans)
            peak=170+np.nonzero(ink[170:935,1000:1060])[0].min()
            low=170+np.nonzero(ink[170:935,1070:1500])[0].max()
            right_high=170+np.nonzero(ink[170:935,1280:1450])[0].min()
            print(n,delta,'line end, peak y, deepest y, right high y',end,peak,low,right_high)
            if n==328255:
                require(low==743<810 and right_high<peak,'initial sketch')
            else:
                require(low==863>810 and right_high>peak,'replacement')
                def bands(y):
                    xs=np.flatnonzero(ink[y,1240:1300])+1240
                    return [(int(group[0]),int(group[-1])) for group in np.split(xs,np.flatnonzero(np.diff(xs)>1)+1) if len(group)]
                require(bands(810)==[(1268,1272)] and (g[810,1262:1268]>220).all(),'horizontal gap')
                require(len(bands(800))==2 and len(bands(830))==1,'drawing sections')
                print('red intervals y800/810/830',*[bands(y) for y in (800,810,830)])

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
