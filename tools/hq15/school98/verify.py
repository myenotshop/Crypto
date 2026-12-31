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
    fixed('../school98/first.md','fee0fcadec2989ee35517b68e8ffd37836b99d7e461154a38d56545e6e4993bc')
    raw=(src/'курс-транскрипции/1. Лекція Структура ринку.srt').read_bytes()
    require(sha(raw)=='1f039e952c504d7fe9c0d001bf9c20628dfb6de6778c3c8dffd0201b1c77c16c','captions')
    with audio.open('rb') as f:
        require(hashlib.file_digest(f,'sha256').hexdigest()=='a3a8462dfc87119e6d89b4053bb9268dc98df3e5f8a4c0addad77f1ad02c4f08','audio')
    speech=parse(raw)
    addresses=fixed('../school84/addresses.tsv','bc8d2ae44904f4ec23c657dc4fdbab4311cf681d0e46c235d5619143962d075c')[1:]
    links=fixed('../school86/links.tsv','953d0e15b7d27d7dee2344dd38f4b505f6a8469a36ae0c94dffe9ebbfb0b5ff8')[1:]


    moves=[
        (2129,2132,'9,23','переход от правила к примеру'),
        (2133,2137,'9,23','коррекция как встречный ход'),
        (2138,2142,'23,25,29,60','на дневном другой статус'),
        (2143,2145,'9,23,28','существенный откат и рост'),
        (2146,2148,'9,23,29','день продаж внутри подъёма'),
        (2149,2149,'-','оценка без однозначной привязки'),
        (2150,2151,'9','повтор вопроса обрывается'),
        (2152,2155,'61,62','вопрос о начале слома'),
        (2156,2158,'62,64','объяснение о трёх телах'),
        (2159,2161,'62,64','первая'),(2162,2163,'62,64','вторая'),
        (2164,2165,'62,64','третья и положение тела'),
        (2166,2166,'64','закрытие сверху'),
        (2167,2168,'64','снова ниже, сохранить обе фразы'),
        (2169,2171,'61,64,69','слом и сходство с CONF'),
        (2172,2174,'65,66,71','различие последствий, указание на момент'),
        (2175,2176,'69','вопрос про цвет при CONF'),
        (2177,2181,'69','цвет безразличен, тело важно'),
        (2182,2183,'64','тот же признак для BOS, в речи повтор'),
        (2184,2186,'64,69','почему тело, разрезано слово об объёме'),
        (2187,2190,'29,64,69','объяснение автора, пример дня'),
        (2191,2194,'64,69','предположение об индикаторе'),
        (2195,2198,'-','попытка показать объём, сомнение'),
        (2199,2201,'-','признание неудачи'),
        (2202,2203,'64,69','обычно, обоснование не измерено'),
        (2204,2207,'64,69','время в диапазоне, тело и тень'),
        (2208,2217,'-','отзыв о вопросах'),(2218,2227,'-','сравнение с прошлой группой и благодарность'),
        (2228,2238,'-','где обещана запись'),(2239,2242,'-','упоминание следующей темы'),
        (2243,2248,'-','тесты и повторное чтение'),(2249,2250,'-','основной пакет'),
        (2251,2256,'-','домашнее задание и проверка для максимального'),
        (2257,2264,'-','ликвидность и согласование даты'),
        (2265,2267,'-','23 часа в Новый год, шутка'),
        (2268,2275,'-','вариант шестого'),(2276,2286,'-','обсуждение тридцатого'),
        (2287,2290,'24,25,29','час, четыре часа и день, допустимы другие'),
        (2291,2297,'22,29','видимость для рынка как довод автора'),
        (2298,2301,'22','возражение против чужой максимы'),
        (2302,2306,'22,26,27','общее направление, без описания точки входа'),
        (2307,2308,'24,29','день один из основных'),
        (2309,2310,'-','обещание опроса'),(2311,2316,'-','прощание и пожелания'),
        (2317,2321,'-','терпение и постепенное обучение'),
        (2322,2324,'-','конец речи')]
    out=[['SRT','начало','конец','заметка','ранее_84','сопоставить_98','смысл_группы','журнал_по_времени','все_PNG_внутри','ссылки_внутри_A','ссылки_внутри_B','ссылки_снаружи_без_повтора']]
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
    require(seen==set(range(2129,2325)),'coverage')
    def cue(n):
        return next((k for k in sorted(speech) if speech[k]['start_ms']<=clock[n]<speech[k]['end_ms']),'-')
    whole={n for n in stamps if speech[2129]['start_ms']<=clock[n]<speech[2324]['end_ms']}

    ids=sorted(whole)

    require(len(ids)==30 and ids[0]==379002 and ids[-1]==407535,'PNG inventory')
    require(len(speech)==2324 and not any(2176<=cue(n)<=2207 for n in ids if cue(n)!='-'),'last demonstration')
    require([cue(n) for n in [384284,384392,384566,384853,384885,384941,385000]]==[2161,2162,2164]+[2166]*4,'count and return')
    require([cue(n) for n in [381574,381595,381618,381830]]==[2146]*3+[2148],'short marks')
    require(speech[2309]['start_ms']-speech[2308]['end_ms']==3230,'poll')
    print('SRT, journal timestamps within cues, cues with PNG, PNG, PNG in gaps',
          len(seen),sum(v[7] for v in out[1:]),sum(v[8]!='-' for v in out[1:]),
          len(ids),[n for n in ids if cue(n)=='-'])
    require(sum(v[7] for v in out[1:])==769,'journal count')
    require(cue(391124)=='-' and speech[2200]['end_ms']<clock[391124]<clock[391235]<speech[2201]['start_ms'],'second attempt')
    require(clock[385000]<speech[2166]['end_ms']<speech[2167]['start_ms'],'upper and lower')
    emit('final.tsv',[['SRT', 'с_мс', 'до_мс', 'заметка', 'карточки_84', 'сопоставить_98', 'смысл_группы', 'PNG_внутри', 'ссылки_A_внутри', 'ссылки_B_внутри', 'ссылки_вне_объединение']]+[r[:7]+r[8:] for r in out[1:]])
    import json,re
    with zipfile.ZipFile(sys.argv[2]) as z:
        logs={s:{v['label']:v for v in json.loads(z.read(f'notes/{s}.json'))} for s in 'AB'}
    rows=[['кадр','мс','№_или_пауза','часть','источник','A','B']]
    for j in range(355,378):
        part=set(logs['A'][f'part-{j}']['images'])
        require(part==set(logs['B'][f'part-{j}']['images']),'part')
        for n in sorted(part):
            if clock[n]<speech[2128]['end_ms']:continue
            sides=[]
            for log in logs.values():
                marked=[]
                for kind in ('part','zoom'):
                    if f"{kind}-{j}" not in log:
                        require(kind=='zoom' and ((log is logs['B'] and j in (372,373)) or (log is logs['A'] and j==377)),"missing journal")
                        continue
                    v=log[f'{kind}-{j}']
                    if n in v['images'] and re.search(rf'(?<![0-9]){n}(?![0-9])',v['reply']['observations']):
                        marked.append(kind)
                sides.append('+'.join(marked) or '-')
            if n in whole or sides!=['-','-'] or clock[n]>=speech[2324]['end_ms'] or clock[n]<speech[2129]['start_ms']:
                rows.append([n,clock[n],cue(n),j,'PNG' if n in whole else 'журнал',*sides])
    numbers=[v[0] for v in rows[1:]]
    require(numbers==sorted(set(numbers)) and whole<=set(numbers),'mentions')
    print('saved references or PNG, of which gaps',len(numbers),sum(cue(n)=='-' for n in numbers))
    emit('mentions.tsv',rows)
    # Keep the dialogue, drawing and subsequent rejection on separate clocks.
    require(len([n for n in clock if clock[n]>=speech[2128]['end_ms']])==941,'last slice')
    require([cue(n) for n in (390519,390520,390751,390753,391235,391953,391979)]==
            [2198,2198,'-','-','-',2205,2205],'drawing chronology')
    require([speech[2199]['start_ms']-clock[n] for n in [390751,390753]]==[723,690],'precedes speech')
    require(speech[2201]['start_ms']-clock[391235]==697,'before no')
    require(390519 in numbers and 390520 in numbers and 390751 in numbers and 390753 in numbers,'references')
    require(clock[390520]-clock[390519]==17 and clock[408782]-clock[408781]==16,'adjacent sheets')
    require(cue(411409)==2324 and cue(411613)=='-' and len([n for n in numbers if clock[n]>=speech[2324]['end_ms']])==6,'tail')
    require([cue(n) for n in [259316,259555,259627,260623,285989]]==[1416,1418,1419,1424,1587],'old cues')
    print('Time before next line: 390751 723 ms, 390753 690 ms, 391235 697 ms')
    print('tail',clock[411613]-speech[2324]['end_ms'],'ms after final cue, last clock exceeds FLAC by',clock[411613]*16-109763243,'samples')
    require(len(stamps)==579 and len(clock)==16673,'archive')
    require(sum(any(t['start_ms']<=ms<t['end_ms'] for ms in stamps.values()) for t in speech.values())==244,'global coverage')
    return ids,cue

def emit(name,rows):
    t=base/name
    data=serial(rows).encode()
    require(t.read_bytes()==data,name)


def bodies(a,points,pattern):
    # Known screen landmarks, not a market detector. x is an interior column off the wick.
    bounds=[]
    for (x,top,bottom),color in zip(points,pattern,strict=True):
        level=a[(top+bottom)//2,x]
        require(max(a[top,x],a[bottom,x])<137 and (145<=level<=165 if color=='Т' else 215<=level<=230),
                ('body',x,top,bottom,level))
        bounds.extend([top,bottom])
    return np.array(bounds,dtype=float)

def february(gray):
    rows=[['кадр_раньше','день_февраля_по_шкале','цвет','x_проба','верх','низ','x_проба_380063','верх_380063','низ_380063']]
    late=gray(380063)
    for n,start,colors,early_points,late_points in [
        (259555,9,'СТСТТСТС',[(1193,365,367),(1204,365,422),(1216,311,422),(1227,311,335),
            (1239,335,340),(1250,291,340),(1262,291,314),(1273,272,314)],
            [(1094,584,586),(1106,584,637),(1118,534,637),(1129,534,556),
             (1141,556,561),(1152,515,561),(1164,515,537),(1176,498,537)]),
        (260623,22,'ТТСТ',[(1196,258,351),(1207,351,496),(1218,474,496),(1230,474,547)],
            [(1242,233,340),(1257,340,506),(1269,482,506),(1281,482,565)])]:
        a=bodies(gray(n),early_points,colors)
        b=bodies(late,late_points,colors)
        # Compare all paired contours under a single shift and scale per early view.
        def residual(x):
            scale,offset=np.polyfit(x,b,1)
            return float(scale),float(np.max(abs(scale*x+offset-b)))
        scale,error=residual(a)
        print(n,'to 380063 y-scale, max residual',round(scale,5),round(error,3))
        require(scale>0 and error<1.5,'poor registration')
        for j in range(1,len(colors)):
            require(residual(np.roll(a,2*j))[1]>1.5,'rotated match')
        # Shift by one bar either way, exclude the non-overlapping ends.
        errors=[]
        for x,y in [(a[:-2],b[2:]),(a[2:],b[:-2])]:
            slope,intercept=np.polyfit(x,y,1)
            errors.append(float(max(abs(slope*x+intercept-y))))
        require(min(errors)>1.5,'one bar offset without wrap')
        print(n,'one bar offset, max errors',*[round(v,3) for v in errors])
        for k,(c,u,v) in enumerate(zip(colors,early_points,late_points,strict=True)):
            rows.append([n,start+k,c,*u,*v])
    emit('alignment.tsv',rows)
    early=gray(259316)
    # Compare the pair BEFORE the third dark candle. The next light is already present.
    bodies(early,[(1265,295,319),(1277,319,324),(1288,274,324)],'ТТС')
    require(early[330:410,1300:1340].min()>200,'right margin')
    print('pair and intervening light visible at 259316, later third at 259555')
def pos(a):
 z=a[455:819,1515:1660]
 # longest vertical dark pointer edge with bright interior to immediate right
 yy,xx=np.where(z<37)
 scores=[]
 for y,x in zip(yy,xx):
  if y>=len(z)-24 or x+14>=z.shape[1]:continue
  t=z[y:y+21,x:x+14]
  k=(t[:13,0]<90).sum()+(t[5:13,1:4]>241).sum()+(t[10:13,4:8]>241).sum()
  scores.append((int(k),int(x)+1515,int(y)+455))
 return max(scores)

def shapes(image,ids,cue,origin,clock):
    def gray(n):
        return np.asarray(image(n).convert('L'),dtype=np.int16)
    february(gray)
    screens=[['PNG','мс','реплика','архив','красный_x_в_области_февраля','вертикаль','линия_до','стрелка_x','стрелка_y','апрель_вертикаль']]
    # Early example: the fourth bar has not been drawn.
    early=gray(285989)
    bodies(early,[(1312,662,710),(1334,710,758),(1358,528,758)],'ТТС')
    require(np.flatnonzero((early[500:800,1378:1396]<=180).any(axis=1)).tolist()==[28],'early next candle')
    sequence=[];guides={};feb={}
    for n in ids:
        im=image(n)
        a=np.asarray(im.convert('L'),dtype=np.int16)
        mark=guide=end=px=py=day='-'
        if 379621<=n<=381830:
            crop=np.asarray(im.crop((960,120,1410,750)),dtype=np.int16)
            y,x=np.where(crop[:,:,0]-crop[:,:,1]>40)
            mark=f'{x.min()+960}-{x.max()+960}'
            feb[n]=mark
        if 384079<=n<=385366:
            peaks=np.flatnonzero((a[310:570,1540:1605]<90).sum(axis=0)>70)+1540
            require(len(peaks)==1,'guide')
            guide=int(peaks[0])
            end=next(x for x in range(1400,1650) if a[712,x]>=140)-1
            require(abs(guide-end)<=1,'guide and line')
            require(guide in (1555,1569,1583,1597),'guide positions')
            day=24+(guide-1555)//14
            score,px,py=pos(a)
            require(score>=45,'arrow')
            sequence.append(day)
            guides[n]=(guide,px,py)
            if n==384566:
                bodies(a,[(1552,681,729),(1566,729,778),(1580,545,778),(1595,497,545)],'ТТСС')
                require(a[580,1597]<137 and a[581,1597]>180 and a[581:711,1597].min()>180,'next low')
                require(a[555,1588]<137 and a[555,1592]>180,'edge of third')
            if n==384885:
                require(guide==1597 and px==1588 and 545<py<570,'separate pointer and guide')
        if n in (402231,407535):
            bodies(a,[(989,326,619)],'Т')
            require(tuple(a[57,[366,440]])==(15,60) and a[620:998,987].max()<137 and a[998,987]>200,'final screen')
        screens.append([n,clock[n],cue(n),origin[n],mark,guide,end,px,py,day])
    require(sequence==[24,24,25,26,26,26,26,26,27,26,27,26,26,26,24,25],sequence)
    require([feb[n] for n in [381574,381595,381618,381830]]==['1092-1117','1092-1117','1108-1171','1082-1196'],'annotations')
    require([guides[k][2]<712 for k in [384750,384853,384885,384941,385000,385126]]==[False,True,True,True,False,False],'vertical motion')
    require(guides[385000]==(1597,1588,730) and guides[385366]==(1569,1584,712),'guide not arrow')
    print('BOS guide days',sequence,'arrow at 384885',guides[384885])
    print('Feb mark spans',feb)
    emit('positions.tsv',[['PNG', 'мс', 'архив', 'реплика', 'красное_x_февраль', 'апрель_вертикаль_день', 'вертикаль_x', 'стрелка_x', 'стрелка_y']]+[[r[i] for i in (0,1,3,2,4,9,5,7,8)] for r in screens[1:]])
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
