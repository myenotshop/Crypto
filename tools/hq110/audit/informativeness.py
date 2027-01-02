"""Read disclosed observations only. No training, scoring the student or choosing a winner."""
from ast import literal_eval
from datetime import datetime
from collections import defaultdict
from pathlib import Path
import re,sys
s=Path(sys.argv[1]).read_text(encoding='utf-8')
def groups(rows):
    g=defaultdict(list)
    for key,value in rows:g[value].append(key)
    return dict(g)
def times(x):
    v=literal_eval(x)
    z=[datetime.strptime('2023 '+t,'%Y %d.%m %H:%M') for t in v]
    if len(z)!=3 or not z[0]<z[1]<z[2]:raise ValueError('order')
    return z
found=re.findall(r'^8ч CONF вниз, линия ([\d.]+) (\[.*?\])$',s,re.M)
assert len(found)==2
c=groups([(k,times(v)[-1]) for k,v in found])
assert len(c)==1
print('CONF time, indistinguishable',c)
pairs=re.findall(r'^8ч BOS .*? LH ([\d.]+) часть тела (\[.*?\]) только закрытие (\[.*?\])$',s,re.M)
assert len(pairs)==2 and len({p[0] for p in pairs})==2
effects=[]
for level,left,right in pairs:
    x,y=times(left),times(right)
    hours=(y[-1]-x[-1]).total_seconds()/3600
    print(level, 'same sequence',x==y,'same day',x[-1].date()==y[-1].date(),'shift hours',hours)
    effects.append(hours)
assert sorted(effects)==[0,8]
print('Interaction, hours',abs(effects[0]-effects[1]))
levels=[(level,times(a)[-1].date()) for level,a,b in pairs]
byday=groups(levels)
assert len(byday)==2
print('BOS date separates levels',byday)
m=re.findall(r'с паузой третье тело ([\d.]+ [\d:]+) \| три подряд впервые ([\d.]+ [\d:]+)',s)
assert len(m)==1 and m[0][0]!=m[0][1]
print('Non-author control only, count variants',m[0])
print('No chosen rule. No independent test.')
