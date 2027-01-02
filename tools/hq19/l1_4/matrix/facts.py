"""Прямой пересчёт дат таблицы по свечам. Без счёта Енота, без порогов и ключей. Всё время UTC.
python3 -IB facts.py СВЕЧИ.json   ряд: [открытие мс, O, H, L, C], цены в десятых"""
import json,sys
from datetime import datetime,timezone,timedelta
D=json.load(open(sys.argv[1]))
def T(s):return int(datetime.strptime('2023-'+s,'%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).timestamp()*1000)
def S(t):return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%d.%m %H:%M')
def hits(r,line,a,sign,part=True,n=3):
    """Закрытия первых n свечей с телом за линией, открытых не раньше a. part: хватает части тела."""
    st=r[1][0]-r[0][0];o=[]
    for t,O,H,L,C in r:
        if t<a:continue
        far=(max(O,C) if part else C)*sign if sign>0 else -(min(O,C) if part else C)
        if far>line*sign:o.append(t+st)
        if len(o)==n:break
    return o
r=D['02.4 рост'];g=lambda a,b,r=r:[x for x in r if T(a)<=x[0]<=T(b)]
w=g('05-04 10:30','05-05 02:00');lo=min(x[3] for x in w)
print('30м минимум между 29380 и 29551:',lo/10,'свечи, открытие',[S(x[0]) for x in w if x[3]==lo])
up=next(x for x in r if x[0]>T('05-04 10:30') and x[2]>293800)
print('30м вершина выше 29380 впервые: свеча',S(up[0]),'известна по закрытию',S(up[0]+1800000),'тело выше',max(up[1],up[4])>293800)
print('30м тел выше 29380 до 05.05 02:30:',len([t for t in hits(r,293800,T('05-04 11:00'),1,n=99) if t<=T('05-05 02:30')]))
for l in (292584,293800,295510):print('30м линия',l/10,'три тела, закрытия',[S(t) for t in hits(r,l,T('05-04 13:00') if l<295510 else T('05-05 06:00'),1)])
q=D['02.5 снижение']
for l in (253216,253000):print('8ч CONF вниз, линия',l/10,[S(t) for t in hits(q,l,T('06-07 00:00'),-1)])
for a,n in (('06-06 08:00','от 25321,6'),('06-10 16:00','от 25300,0')):
    m=max((x for x in q if T(a)<x[0]<=T('06-15 08:00')),key=lambda x:x[2]);print('8ч вершина отрезка',n,'до CONF:',m[2]/10,S(m[0]))
for l in (273944,264305):
    print('8ч BOS вверх после CONF, LH',l/10,'часть тела',[S(t) for t in hits(q,l,T('06-15 16:00'),1)],'только закрытие',[S(t) for t in hits(q,l,T('06-15 16:00'),1,False)])
print('Контроль: линия 29258,4, точка наша, не автора. Подряд или с паузой')
h=hits(r,292584,T('05-04 13:00'),1,n=99);run=[t for t in h if t-1800000 in h and t-3600000 in h]
print('  с паузой третье тело',S(h[2]),'| три подряд впервые',S(run[0]))
p=lambda a,b,c:round(100*(b-c)/(b-a),1)
print('30м доля одного и того же отката до 28618,3: от 28080',p(28080,29551,28618.3),'| от 28660',p(28660,29551,28618.3))
print('30м последний откат на рисунке, точка на краю:',p(28618.3,29840,28957.8))
print('импульсный рисунок:',p(21804,24517.2,23777),'| эпизод 20:',round(p(38545,53090.9,50512.7),1))
