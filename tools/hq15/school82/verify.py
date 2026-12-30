"""Read only saved L1 evidence. No calls to editor, student or exchange."""
from pathlib import Path
from collections import Counter
import sys,io,zipfile
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'school81'))
from audit import packs,require,serial,fixed
focus=((1352,1377),(1813,1829),(2017,2035))
extra=((1378,1391),(1803,1812),(2036,2058))
anchors=[
(250470,'заготовка HL справа'),(251396,'контрпример в диапазоне'),(252382,'ранний минимум'),
(253741,'новый минимум'),(254007,'восстановление до подтверждения'),
(254407,'три тела уже видны'),(254482,'заготовка отдельно'),
(254666,'выделение диапазона'),(254849,'обводка минимума'),(255003,'перемещение точки'),
(255139,'подпись'),(255333,'копия'),
(327601,'исходная опора'),(328255,'вариант выше'),(328660,'вариант ниже'),
(329386,'более низкая HL уже подписана'),(329476,'выделение'),(329566,'перенос'),
(329608,'подписана вторая HH'),(329691,'продлена CONF'),(330582,'выделен прокол'),
(330973,'объяснение диапазона'),(331198,'состояние до удаления'),
(361838,'отскок вверх'),(362165,'откат вниз'),(362709,'выделение кривой'),
(363499,'выбранный период'),(365153,'начало сравнения светлых'),
(365206,'22 мая'),(365296,'21 мая'),(365346,'19 мая'),(365500,'24 мая'),
(365609,'24 мая'),(365722,'22 мая'),(365755,'22 мая'),(365789,'23 мая'),
(365794,'23 мая'),(365803,'23 мая'),(365866,'добавлена тёмная'),
(366023,'24 мая'),(366103,'26 мая'),(366104,'26 мая'),(366204,'последняя пара'),
(366318,'24 мая'),(366367,'проверка формы'),(366395,'обведена нижняя тень')]
def owner(rows,ms):
    matches=[i for i,(lo,hi) in rows.items() if lo<=ms<hi]
    require(len(matches)<=1,'overlap')
    return matches[0] if matches else None
def window(row,k):
    return any(lo<=k<=hi for lo,hi in row)
def choose(n,ms,receipts):
    if n not in receipts:return 'журнал'
    require(receipts[n]==ms,'bad clock')
    return 'PNG'
def interval(a,b):
    lo,hi=max(a[0],b[0]),min(a[1],b[1])
    return ('разрыв' if hi<lo else 'касание' if hi==lo else 'перекрытие',hi-lo)
def pixels(img,x,lo,hi):
    return tuple(y for y in range(lo,hi) if img.getpixel((x,y))<130)
def count_teal(im,x1,x2):
    roi=im.crop((x1,340,x2,1030))
    data=roi.get_flattened_data() if hasattr(roi,"get_flattened_data") else roi.getdata()
    return sum(g-r>35 and b-r>20 for r,g,b in data)
def measure(pic):
    for n in (254407,254482):
        raw=pic(n)
        im=raw.convert('L')
        require(max(im.getpixel((x,509)) for x in range(1250,1300))<148,'CONF y')
        bounds=[pixels(im,x,240,700) for x in (1379,1394,1410)]
        require(bounds==[(350,629),(348,350),(348,409)],'three bodies')
        require(count_teal(raw,1030,1260)==0 and count_teal(raw,1530,1660)>700,'HL region')
        print(n,'level y509, body bounds',bounds,'HL on right')
    expected=[(596,718),(596,701),(694,701),(694,783),(651,783),(651,665),(637,665)]
    for n in (366204,366318,366367):
        im=pic(n).convert('L')
        xs=(1230,1241,1253,1265,1278,1290,1299)
        bodies=[pixels(im,x,565,805) for x in xs]
        require(bodies==expected,'boundary changed')
        shades=''.join('W' if im.getpixel((x,(u+v)//2))>185 else 'D' for x,(u,v) in zip(xs,bodies))
        require(shades=='WDWDWDW','alternation')
        require(interval(*bodies[3:5])==('перекрытие',89) and interval(*bodies[5:])==('перекрытие',14),'overlap')
        print(n,shades,bodies)
    for n,want in [(365206,1256),(365296,1244),(365346,1221),(365500,1279),(365609,1279),(365722,1256),(365755,1256),(365789,1268),(365794,1268),(365803,1268),(366023,1279),(366103,1302),(366104,1302),(366318,1279)]:
        im=pic(n).convert('L')
        found=[x for x in range(1211,1350) if sum(im.getpixel((x,y))<90 for y in range(315,515))>55]
        require(found==[want],f'guide {n}')
        print(n,'guide x',want)
def tests():
    test={1:(5,10),2:(10,14),3:(16,20)}
    require([owner(test,t) for t in [4,5,9,10,14,15,16,20]]==[None,1,1,2,None,None,3,None],'half-open')
    require(choose(3,10,{4:10})=='журнал','time is not identity')
    for fn in (lambda:choose(3,10,{3:11}),lambda:owner({1:(5,9),2:(7,10)},8)):
        try:fn()
        except ValueError:pass
        else:raise AssertionError('bad input')
    require([interval((3,9),x) for x in ((1,2),(1,3),(1,4))]==[('разрыв',-1),('касание',0),('перекрытие',1)],'edge cases')
    print('boundaries, overlap, gap, clock mismatch and identity checks passed')
def main():
    tests()
    p,q=map(Path,sys.argv[1:3])
    stamps,orig,links,times=packs(p,q)
    rows={int(i):(int(lo),int(hi)) for i,lo,hi,*_ in [s.split('\t') for s in fixed('../school79/timeline.tsv','c4e760c1bd80d0a15c6a98a71f5d4e3028db99707818046445bbd218b4b91a65')[1:]]}
    cue={n:owner(rows,t) for n,t in times.items() if 4150000<=t<4262000 or 5450000<=t<5530000 or 6000000<=t<6120000}
    require(len({n for n,_ in anchors})==len(anchors),'duplicate')
    require(all(cue[n]==k for n,k in [(254407,1385),(254482,1386),(255003,1388),(329386,None),(329691,None),(365789,2049),(365794,None),(365803,2050),(366103,2051),(366104,2052),(366204,2053)]),'sync')
    table=[['кадр','мс','внутри_SRT','источник','где_искать','смысл_или_дата_под_вертикалью']]
    for n,note in anchors:
        table.append([n,times[n],cue[n] or '-',choose(n,times[n],stamps),orig.get(n,'-'),note])
    route=[['№','мс_начала','мс_конца','вид','кадров_по_времени','PNG','общая_ссылка_по_времени','кандидат_без_картинки']]
    for k,(lo,hi) in rows.items():
        if not window(focus+extra,k):continue
        nums=sorted(n for n,i in cue.items() if i==k)
        require(nums,'no receipt')
        both=set(nums)&links[0][k]&links[1][k]
        available=set(nums)&stamps.keys()
        if window(focus,k):require(not available,'new evidence')
        candidate=min(nums,key=lambda n:(n not in both,n not in links[0][k]|links[1][k],abs(2*times[n]-lo-hi),n))
        route.append([k,lo,hi,'ядро' if window(focus,k) else 'рядом',len(nums),','.join(map(str,sorted(available))) or '-',len(both),candidate if not available else '-'])
    require(len(route)==110,'coverage')
    for tag in ['ядро','рядом']:
        rr=[r for r in route if r[3]==tag]
        print(tag,len(rr),'PNG in cues',sum(r[5]!='-' for r in rr),'joint locator in cues',sum(r[6]>0 for r in rr))
    print('anchors',Counter(r[3] for r in table[1:]))
    with zipfile.ZipFile(p) as z0,zipfile.ZipFile(q) as ze:
        def pic(n):
            require(n in stamps,'missing bytes')
            return Image.open(io.BytesIO((z0 if '0' in orig[n] else ze).read(f'frames/f{n:08}.png'))).convert('RGB')
        measure(pic)
    for name,data in [('anchors.tsv',table),('route.tsv',route)]:
        raw=serial(data).encode()
        if sys.argv[4:]==['--generate']:(here/name).write_bytes(raw)
        require((here/name).read_bytes()==raw,'changed '+name)
    print('only previous evidence, no exercise or grade')
if __name__=='__main__':main()
