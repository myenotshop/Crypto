"""Сверка прежней таблицы пригодности. Не читает ключей и не запускает ученика."""
from pathlib import Path
import sys, re
FIELDS=('02.2','02.3','02.4–02.6','02.7')
def table(text):
    out={}
    for row in text.splitlines():
        cols=[x.strip().replace('**','') for x in row.split('|')[1:-1]]
        if cols and cols[0] in FIELDS and len(cols)==6 and all(re.fullmatch('[0-9]+',s) for s in cols[1:]):
            if cols[0] in out:raise ValueError('Дубль')
            out[cols[0]]=tuple(map(int,cols[1:]))
    if set(out)!=set(FIELDS):raise ValueError('Неполная таблица')
    return out

def summarize(a,shown=None,replies=None):
    before,v1,v2,kept,minimum=a
    if not before>=v1>=v2>=kept>=0 or minimum<=0:raise ValueError('Проверить знаменатели')
    if shown is not None and not 0<=shown<=kept:raise ValueError('Предъявлено больше доступного')
    if replies is not None:
        if shown is None or len(replies)!=4 or min(replies)<0 or sum(replies)!=shown:raise ValueError('Потеря или дубль исхода')
    return [before, before-v1,v1-v2,v2-kept,kept,round(100*kept/before,2) if before else None,minimum,max(0,minimum-kept),shown,replies]

def reject(fn):
    try:fn()
    except ValueError:return
    raise AssertionError('пропущена порча')

if __name__=='__main__':
    raw=Path(sys.argv[1]).read_text()
    data=table(raw)
    print('Было, убраны по шагам 1/2/3, осталось, % пригодных, минимум, нехватка, предъявлено, исходы')
    for k in FIELDS: print(k,summarize(data[k]))
    q=data['02.7']
    if summarize(q)[-2:]!=[None,None]:raise AssertionError('Нельзя выводить ответы из отсева')
    reject(lambda:table(raw+chr(10)+raw))
    reject(lambda:table(raw.replace('02.7','02.X')))
    reject(lambda:summarize((2,1,3,1,1)))
    reject(lambda:summarize(q,replies=(0,0,92,0)))
    reject(lambda:summarize(q,100,(8,0,92,0)))
    reject(lambda:summarize(q,8,(8,0,1,0)))
    reject(lambda:summarize(q,8,(7,0,0,0)))
    print('7 invalid cases rejected. Outcomes unknown, no scoring.')
