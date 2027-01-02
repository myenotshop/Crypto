"""Проверка чувствительности на раскрытых данных. Входы facts.txt и points.json."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime
from ast import literal_eval
import re, sys, json
facts=Path(sys.argv[1]).read_text(encoding="utf-8")
series=json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))['02.4 рост']['точки']
def third(s):
    times=literal_eval(s)
    if len(times)!=3: raise ValueError(s)
    parsed=[datetime.strptime('2023 '+x,'%Y %d.%m %H:%M') for x in times]
    if not parsed[0]<parsed[1]<parsed[2]:raise ValueError(s)
    return parsed[-1]
events={key: (third(a),third(b)) for key,a,b in re.findall(r'LH ([.0-9]+) часть тела (\[.*?\]) только закрытие (\[.*?\])',facts)}
if set(events)!={'27394.4','26430.5'}:raise ValueError(events)
for i in (0,1):
    a,b=[events[key][i] for key in ('27394.4','26430.5')]
    print(('часть тела','только закрытие')[i],(a-b).total_seconds()/3600,'ч')
for key,(a,b) in events.items():
    print('переход к закрытию',key,(b-a).total_seconds()/3600,'ч')
p={Decimal(str(v)) for _,_,v,_ in series}
high,low=Decimal('29551'),Decimal('28618.3')
values=[]
for base in [Decimal('28080'),Decimal('28660')]:
    if not {high,low,base}<=p:raise ValueError(base)
    v=(high-low)*100/(high-base)
    print(base,round(v,2),'%', 'ниже начала',low<base)
    values.append(v)
print('разница, п.п.',round(values[1]-values[0],2))
