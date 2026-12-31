"""В62. Открытые примеры для преподавателей, без обучения и зачёта."""


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


# Все цены кратны 0.5. Порядок O,H,L,C. Нумерация свечей с единицы.
# 3. Начальное направление известно, прежняя вершина 105.
A = [(103,106,102,105),(105,110,104,109),(109,109.5,106,107),
     (107,108,104,105),(105,106,102,103)]
# 4, 5. Слева задан растущий ход с прежней HL 95 и предыдущей вершиной 108.
B = [(106,110,105,109),(109,109.5,106,107),(107,108,103,104),
     (104,105,100,101),(101,106,100.5,105),(105,108,104,107),
     (107,107.5,102.5,104),(104,112,103,111),(111,111.5,108,109),
     (109,111,107,108),(108,109.5,107.5,109),(109,113,108,112)]
# 6. До фрагмента уже установлена LL 90.
C = [(92,93,88,89),(89,89.5,86,87),(87,89.5,86.5,89)]
# 7. Уже подтверждён HL 100. Меньший откат дал локальную впадину 102.5.
D = [(106,107,103,104),(104,105,102.5,103),(103,106,103,105),
     (105,106,101,102),(102,102.5,100.5,101),(101,102,100.5,101.5),
     (101.5,102,98,99),(99,99.5,97,98),(98,99,96,97)]
# 8. Слом вниз принят до фрагмента. Прежняя вершина 118, первый минимум хода 96.
E = [(99,100,96,97),(97,100,96.5,99),(99,102,98,101),
     (101,104,100,103),(103,103.5,99,100),(100,101,96.5,97),
     (97,98,94,95),(95,95.5,93,94),(94,95,92,93)]

NONE = "NO_EVENT"
LACK = "INSUFFICIENT"
SILENT = None


def validate(bars, gap=None):
    for n,(o,h,l,c) in enumerate(bars,1):
        check(0<l<=min(o,c)<max(o,c)<=h, "неверная свеча")
        if n>1:
            check((bars[n-2][3]!=o)==(n==gap), "незаданный разрыв")


def mirror(bars):
    return [(200-o,200-l,200-h,200-c) for o,h,l,c in bars]


def extreme(r, d):
    return r[1 if d>0 else 2]


def correction(bars, pos, direction, prior):
    # Проверяем только заданного кандидата и тройку сразу за ним.
    if direction is None or prior is None: return LACK
    if len(bars)<pos+3: return NONE
    d=direction
    peak=extreme(bars[pos-1],d)
    if d*(peak-prior)<=0: return NONE
    for j in range(pos,pos+3):
        o,_,_,c=bars[j]
        if d*(extreme(bars[j],d)-peak)>=0 or d*(c-o)>=0 or d*(c-bars[j-1][3])>=0:
            return NONE
    return ("HH" if d>0 else "LL",pos,peak,pos+3)


def hits(bars,level,d,first,mode="body"):
    out=[]
    for i in range(first,len(bars)+1):
        o,h,l,c=bars[i-1]
        values={"body":max(d*(o-level),d*(c-level)),
                "close":d*(c-level),"wick":d*(extreme(bars[i-1],d)-level)}
        if values[mode]>0: out.append(i)
    return out


def event(bars,level,d,first,label,mode="body"):
    if level is None or d is None: return LACK
    seen=hits(bars,level,d,first,mode)
    for j in seen[2:]:
        if d*(bars[j-1][3]-level)>0:
            return label,level,j
    return NONE


def support(bars,level,d,first,old):
    if old is None: return LACK
    at=event(bars,level,d,first,"CONF")
    if at in (NONE,LACK): return at
    # В B и E край строго внутри движения. Выбор граничных свечей роли не играет.
    best=max(range(2,at[2]+1),key=lambda n:-d*extreme(bars[n-1],-d))
    p=extreme(bars[best-1],-d)
    check(d*(p-old)>0, "здесь нет случая выноса за прежнюю опору")
    return ("HL" if d>0 else "LH",best,p,at[2])


def status(answer, target):
    if answer is SILENT: return "omission"
    return "match" if answer==target else "replacement"


def verify_pair(before, after, unknown, expected):
    check(before==NONE and after==expected and unknown==LACK, "ошибка пары")
    for target in (before,after,unknown):
        check(status(SILENT,target)=="omission", "молчание принято за ответ")
        check(status(target,target)=="match", "верный ответ отклонён")
        for wrong in (before,after,unknown):
            if wrong!=target: check(status(wrong,target)=="replacement", "подмена ответа")


def trial(flip):
    transform = mirror if flip else list
    price = (lambda x:200-x) if flip else (lambda x:x)
    d = -1 if flip else 1
    a,b,c,e7,e8 = map(transform,(A,B,C,D,E))
    for rows in (a,b,c,e7,e8):
        validate(rows)
        check(mirror(mirror(rows))==rows,"зеркало")
    hh,ll,hl,lh=("LL","HH","LH","HL") if flip else ("HH","LL","HL","LH")
    p=price
    # 3. Геометрический Swing уже есть на свече 3.
    check(all(d*(extreme(a[1],d)-extreme(a[k],d))>0 for k in (0,2)), "не Swing")
    verify_pair(correction(a[:4],2,d,p(105)),correction(a,2,d,p(105)),
                correction(a,2,None,p(105)),(hh,2,p(110),5))
    # 4, 5. Одна последовательность, два вопроса, одно семейство.
    check(correction(b[:4],1,d,p(108))==(hh,1,p(110),4),"не готов HH")
    check(hits(b,p(110),d,5)==[8,9,12],"тела за уровнем")
    check(hits(b,p(110),d,5,"close")==[8,12],"закрытия")
    check(hits(b,p(110),d,5,"wick")==[8,9,10,12],"тени")
    check(all(d*(extreme(b[6],-d)-extreme(b[k],-d))<0 for k in (5,7)),"нет ловушки")
    verify_pair(support(b[:11],p(110),d,5,p(95)),support(b,p(110),d,5,p(95)),
                support(b,p(110),d,5,None),(hl,4,p(100),12))
    verify_pair(event(b[:11],p(110),d,5,"CONF"),event(b,p(110),d,5,"CONF"),
                event(b,None,d,5,"CONF"),("CONF",p(110),12))
    check(event(b,p(110),d,5,"CONF","close")==NONE,"смешаны закрытия и тела")
    # Альтернатива с разрывом 9->10. Здесь три закрытия, тень 10, выход 11.
    gap=transform(B[:7]+[(104,109,103,108),(108,112,107,111),(109,111,107,108),
                         (108,112,107,111),(111,113,110.5,112)])
    validate(gap,gap=10)
    for mode in ("body","close"):
        check(hits(gap,p(110),d,5,mode)==[9,11,12], "вариант с разрывом")
    # Заполнение разрыва без изменения H,L,C №10 превращает тень в тело.
    joined=list(gap)
    joined[9]=(joined[8][3],)+joined[9][1:]
    validate(joined)
    check(event(joined,p(110),d,5,"CONF")==("CONF",p(110),11),"сдвиг события")
    # 6. Третий цвет другой. Закрытие остаётся за линией.
    check([d*(r[3]-r[0])>0 for r in c]==[False,False,True],"цвет")
    verify_pair(event(c[:2],p(90),-d,1,"CONF"),event(c,p(90),-d,1,"CONF"),
                event(c,None,-d,1,"CONF"),("CONF",p(90),3))
    # 7. Три тела за 102.5 уже к шестой свече. Событие за 100 только на девятой.
    check(event(e7[:6],p(102.5),-d,4,"BOS")==("BOS",p(102.5),6),"ловушка BOS")
    check(event(e7[:6],p(100),-d,4,"BOS")==NONE,"ложный BOS")
    verify_pair(event(e7[:8],p(100),-d,4,"BOS"),event(e7,p(100),-d,4,"BOS"),
                event(e7,None,-d,4,"BOS"),("BOS",p(100),9))
    # 8. Спрашиваем о переносе. Известная действующая опора остаётся до события.
    check(correction(e8[:4],1,-d,p(100))==(ll,1,p(96),4),"нет LL")
    transfer=lambda rows,old:support(rows,p(96),-d,5,old)
    verify_pair(transfer(e8[:8],p(118)),transfer(e8,p(118)),
                transfer(e8,None),(lh,4,p(104),9))
    levels=[]
    for n in range(4,10):
        answer=transfer(e8[:n],p(118))
        levels.append(p(118) if answer==NONE else answer[2])
    check(levels==[p(118)]*5+[p(104)],"ранний перенос")


if __name__=="__main__":
    for reflected in (False,True):
        trial(reflected)
    print("OK · 6 вопросов × 2 направления · 5 исходных семейств · пауза и разрыв")
