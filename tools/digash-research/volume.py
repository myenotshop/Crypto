"""Независимый расчёт относительного объёма из закрытых минут. Без сети, ордеров и изменения входных файлов."""
from math import isfinite
from collections import defaultdict
from datetime import datetime, timezone
import csv, argparse
from pathlib import Path

WINDOWS=((5,120),(15,120),(1440,10080))

def compute(data,asof):
    # Времена открытия свечей в Unix-миллисекундах. Граница asof исключена.
    if asof%60000: raise ValueError('Граница должна быть на начале минуты')
    groups=defaultdict(dict)
    for r in data:
        ts=int(r['open_ms'])
        if ts>=asof: continue
        key=r['symbol'].strip().upper()
        val=float(r['quote_volume'])
        if not key or ts%60000 or not isfinite(val) or val<0:
            raise ValueError('Проверьте тикер, минуту и объём')
        g=groups[key]
        if ts in g and g[ts]!=val: raise ValueError('Конфликт объёмов '+key+' '+str(ts))
        g[ts]=val
    for key,g in sorted(groups.items()):
        for last,prior in WINDOWS:
            values=[g.get(asof-60000*i) for i in range(1,last+prior+1)]
            if None in values:
                yield key,asof,last,prior,None,'missing_minutes',values.count(None)
                continue
            base=sum(values[last:])/prior
            if not base:
                yield key,asof,last,prior,None,'zero_base',0
                continue
            ratio=sum(values[:last])/last/base
            yield key,asof,last,prior,round(ratio,6),'ok',0

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('input',type=Path)
    arg.add_argument('asof',help='2026-12-22T08:00:00Z')
    arg.add_argument('output',type=Path)
    p=arg.parse_args()
    t=datetime.fromisoformat(p.asof.replace('Z','+00:00'))
    if t.tzinfo is None or t.second or t.microsecond: raise ValueError('Нужны часовой пояс и целая минута')
    with p.input.open(encoding='utf-8-sig',newline='') as f:
        result=list(compute(csv.DictReader(f),int(t.timestamp()*1000)))
    if not result: raise ValueError('Нет свечей до указанной границы')
    with p.output.open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['symbol','asof_ms','current_minutes','base_minutes','ratio','status','missing_count'])
        writer.writerows(result)
