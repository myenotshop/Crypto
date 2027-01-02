"""Читает OPS04.md. Текстовые окна Л1, время между событиями, без модели."""
import sys,re
from pathlib import Path
from datetime import datetime

def read(text):
    data=[]
    for part in text.split('## Контрольное окно · Лекция 1, №')[1:]:
        part=part.split('\n## ')[0]
        lo,hi=map(int,part.split(' · ')[0].split('–'))
        stamps=re.findall(r'\d\d:\d\d:\d\d',part.split('\n\n')[1])[:2]
        if len(stamps)!=2 or data and (lo!=data[-1][1]+1 or stamps[0]!=data[-1][3]):
            raise ValueError('Разрыв')
        start,end=[datetime.strptime(t,'%H:%M:%S') for t in stamps]
        row=next(x for x in part.splitlines() if re.match(r'- (?:Весь проход|Календарное|В календарном|По событиям PR)',x) and 'ASK' in x)
        total,first=map(int,re.findall(r'\b(\d+) с\b',row)[:2])
        if not (0<first<total==(end-start).total_seconds()):raise ValueError(row)
        data.append((lo,hi,*stamps,total,first))
    if len(data)!=8 or data[0][0]!=409 or data[-1][1]!=2324:raise ValueError('Границы')
    return data

if __name__=='__main__':
    text=Path(sys.argv[1]).read_text(encoding='utf8')
    data=read(text)
    for i in (0,1):
        rows=data[i:]
        total=sum(t[4] for t in rows)
        before=sum(t[5] for t in rows)
        print(rows[0][0],rows[-1][1],len(rows),total,before,total-before,round(100*(total-before)/total,2))
    for n in range(8):
        corrupted=text.replace('## Контрольное окно · Лекция 1, №'+str(data[n][0]),'## Removed')
        try:read(corrupted)
        except ValueError:pass
        else:raise AssertionError(n)
    print('8 missing-window checks passed')
